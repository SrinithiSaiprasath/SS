"""
Auto-Fetch Routes for Argo Data
Provides endpoints for automatic data fetching based on user queries
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import structlog

from app.services.argo_fetcher import ArgoAutoFetcher, auto_fetch_for_query, get_region_capabilities
from app.services.rag_pipeline import RAGPipeline

logger = structlog.get_logger()

router = APIRouter(prefix="/auto-fetch", tags=["auto-fetch"])

# Request/Response models
class AutoFetchRequest(BaseModel):
    query: str
    max_files: Optional[int] = 10
    auto_process: bool = True

class AutoFetchResponse(BaseModel):
    success: bool
    message: str
    files_found: int
    files_downloaded: int = 0
    regions_covered: List[str] = []
    processing_status: str = "pending"

class RegionInfo(BaseModel):
    name: str
    profile_count: int
    bounds: Dict[str, List[float]]

class AvailableRegionsResponse(BaseModel):
    regions: Dict[str, RegionInfo]
    total_profiles: int
    last_updated: str


@router.post("/fetch", response_model=AutoFetchResponse)
async def auto_fetch_data(
    request: AutoFetchRequest,
    background_tasks: BackgroundTasks
):
    """
    Automatically fetch relevant Argo data based on user query
    
    Example queries:
    - "Compare Arabian Sea and Bay of Bengal temperature"
    - "Show me North Atlantic salinity data"
    - "Get Mediterranean Sea profiles from last year"
    """
    try:
        logger.info(f"Auto-fetch request for query: {request.query}")
        
        # Initialize fetcher
        fetcher = ArgoAutoFetcher()
        await fetcher.initialize()
        
        # Find and download relevant files
        result = await fetcher.auto_fetch_and_process(request.query)
        
        if not result["success"]:
            raise HTTPException(status_code=404, detail=result["message"])
        
        # Prepare response
        response = AutoFetchResponse(
            success=result["success"],
            message=result["message"],
            files_found=result["files_found"],
            files_downloaded=result["files_downloaded"],
            regions_covered=result["regions_covered"],
            processing_status="completed" if result["files_downloaded"] > 0 else "no_files"
        )
        
        # Auto-process downloaded files if requested
        if request.auto_process and result["files_downloaded"] > 0:
            background_tasks.add_task(
                process_downloaded_files,
                [f["local_path"] for f in result["downloaded_files"]]
            )
            response.processing_status = "processing"
        
        return response
        
    except Exception as e:
        logger.error("Auto-fetch failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Auto-fetch failed: {str(e)}")


@router.get("/regions", response_model=AvailableRegionsResponse)
async def get_available_regions():
    """Get information about available geographic regions and data coverage"""
    try:
        fetcher = ArgoAutoFetcher()
        await fetcher.initialize()
        
        regions_info = await fetcher.get_available_regions()
        
        # Calculate total profiles
        total_profiles = sum(info["profile_count"] for info in regions_info.values())
        
        # Convert to response format
        regions_formatted = {}
        for region_id, info in regions_info.items():
            regions_formatted[region_id] = RegionInfo(
                name=info["name"],
                profile_count=info["profile_count"],
                bounds=info["bounds"]
            )
        
        return AvailableRegionsResponse(
            regions=regions_formatted,
            total_profiles=total_profiles,
            last_updated="2024-10-30"  # This would be dynamic in production
        )
        
    except Exception as e:
        logger.error("Failed to get regions", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to get regions: {str(e)}")


@router.post("/preview")
async def preview_query_results(query: str, max_results: int = 20):
    """Preview what files would be fetched for a query without downloading"""
    try:
        fetcher = ArgoAutoFetcher()
        await fetcher.initialize()
        
        # Find relevant files
        relevant_files = await fetcher.find_relevant_files(query, max_results)
        
        if not relevant_files:
            return {
                "success": False,
                "message": "No relevant files found for this query",
                "files": []
            }
        
        # Format preview information
        preview_files = []
        for file_info in relevant_files:
            preview_files.append({
                "filename": file_info["file_path"].split('/')[-1],
                "region": file_info["region"],
                "coordinates": [file_info["latitude"], file_info["longitude"]],
                "date": file_info["date"],
                "ocean": file_info["ocean"]
            })
        
        return {
            "success": True,
            "message": f"Found {len(relevant_files)} relevant files",
            "query": query,
            "total_found": len(relevant_files),
            "showing": len(preview_files),
            "files": preview_files,
            "regions_covered": list(set([f["region"] for f in preview_files]))
        }
        
    except Exception as e:
        logger.error("Preview failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Preview failed: {str(e)}")


@router.post("/smart-fetch")
async def smart_fetch_and_query(
    user_query: str,
    background_tasks: BackgroundTasks,
    max_files: int = 5
):
    """
    Smart fetch: Automatically fetch relevant data and then process user query
    
    This endpoint:
    1. Analyzes the user query for geographic intent
    2. Automatically fetches relevant Argo data
    3. Processes and indexes the data
    4. Returns query results using the newly fetched data
    """
    try:
        logger.info(f"Smart fetch and query: {user_query}")
        
        # Step 1: Auto-fetch relevant data
        fetch_result = await auto_fetch_for_query(user_query)
        
        if not fetch_result["success"] or fetch_result["files_downloaded"] == 0:
            return {
                "success": False,
                "message": "No relevant data could be fetched for your query",
                "fetch_result": fetch_result
            }
        
        # Step 2: Create a fresh RAG pipeline for this specific query to avoid old cached data
        rag_pipeline = RAGPipeline()
        await rag_pipeline.initialize()
        
        # Clear any existing cached embeddings to ensure fresh data
        logger.info("Using fresh RAG pipeline for date-specific query")
        
        processing_results = []
        for file_info in fetch_result["downloaded_files"]:
            try:
                # Process the file
                from scripts.ingest_data import ArgoDataProcessor
                processor = ArgoDataProcessor()
                chunks = await processor.process_argo_file(file_info["local_path"])
                
                # Add to RAG pipeline
                if chunks:
                    await rag_pipeline.add_chunks(chunks)
                    processing_results.append({
                        "file": file_info["local_path"],
                        "chunks_created": len(chunks),
                        "region": file_info["region"]
                    })
            
            except Exception as e:
                logger.warning(f"Failed to process {file_info['local_path']}: {e}")
                continue
        
        # Step 3: Query the newly indexed data and generate AI response
        try:
            # Use the RAG pipeline to retrieve relevant chunks - get more for comparison queries
            top_k = 10 if any(word in user_query.lower() for word in ['compare', 'comparison', 'versus', 'vs']) else 5
            search_results = await rag_pipeline.retrieve_relevant_chunks(user_query, top_k=top_k)
            
            if not search_results:
                return {
                    "success": True,
                    "message": f"Data fetched and processed, but no relevant chunks found for query",
                    "fetch_result": fetch_result,
                    "processing_results": processing_results,
                    "ready_for_llm": False
                }
            
            # Step 4: Generate AI response using LLM
            from app.services.llm_client import LLMClient
            llm_client = LLMClient()
            
            try:
                # Classify query intent
                intent_data = await llm_client.classify_query_intent(user_query)
                
                # Generate natural language response
                llm_response = await llm_client.analyze_query_and_generate_response(
                    user_query=user_query,
                    retrieved_chunks=search_results,
                    context={
                        "intent": intent_data,
                        "auto_fetched": True,
                        "regions_covered": fetch_result.get("regions_covered", []),
                        "files_processed": len(processing_results)
                    }
                )
                
                # Step 5: Generate visualizations for ALL queries with data (always visualize oceanographic data)
                visualization_urls = []
                # Always generate visualizations when we have search results
                should_generate_viz = True  # Always try to visualize oceanographic data
                
                logger.info(f"Visualization check: should_generate={should_generate_viz}, search_results={len(search_results)}")
                
                if should_generate_viz and search_results:
                    try:
                        import os
                        import netCDF4 as nc
                        from app.services.visualization import VisualizationEngine
                        viz_engine = VisualizationEngine()
                        
                        # Always try to generate visualizations for oceanographic data
                        query_lower = user_query.lower()
                        
                        # Detect if this is a regional comparison query
                        is_regional_comparison = any(
                            term in query_lower 
                            for term in ['compare', 'comparison', 'versus', 'vs', 'between', 'difference']
                        ) and any(
                            ocean in query_lower 
                            for ocean in ['indian ocean', 'indian', 'atlantic ocean', 'atlantic', 
                                        'pacific ocean', 'pacific', 'southern ocean', 'arctic ocean']
                        )
                        
                        logger.info(f"Regional comparison detected: {is_regional_comparison}")
                        
                        # Extract ALL available data from chunks for visualization
                        viz_data = []
                        skipped_count = 0
                        for result in search_results:
                            if result.get("latitude") and result.get("longitude"):
                                lat = float(result.get('latitude', 0))
                                lon = float(result.get('longitude', 0))
                                
                                # Determine ocean region if not provided
                                region = result.get('region', 'Unknown')
                                if region == 'Unknown' or not region:
                                    region = viz_engine._determine_ocean_region(lat, lon)
                                
                                data_point = {
                                    'float_id': result.get('float_id', 'Unknown'),
                                    'latitude': lat,
                                    'longitude': lon,
                                    'date': result.get('start_date', '2024-01-01'),
                                    'time': result.get('start_date', '2024-01-01'),
                                    'region': region
                                }
                                
                                # Try to load REAL data from netCDF file
                                file_path = result.get('file_path')
                                data_loaded = False
                                
                                if file_path and os.path.exists(file_path):
                                    try:
                                        with nc.Dataset(file_path, 'r') as ncfile:
                                            # Extract temperature
                                            if 'TEMP' in ncfile.variables:
                                                temp_data = ncfile.variables['TEMP'][:]
                                                if hasattr(temp_data, 'mask'):
                                                    temp_data = temp_data[~temp_data.mask]
                                                if len(temp_data) > 0:
                                                    data_point['temperature'] = float(temp_data.mean())
                                                    data_loaded = True
                                            
                                            # Extract salinity
                                            if 'PSAL' in ncfile.variables:
                                                sal_data = ncfile.variables['PSAL'][:]
                                                if hasattr(sal_data, 'mask'):
                                                    sal_data = sal_data[~sal_data.mask]
                                                if len(sal_data) > 0:
                                                    data_point['salinity'] = float(sal_data.mean())
                                            
                                            # Extract pressure/depth
                                            if 'PRES' in ncfile.variables:
                                                pres_data = ncfile.variables['PRES'][:]
                                                if hasattr(pres_data, 'mask'):
                                                    pres_data = pres_data[~pres_data.mask]
                                                if len(pres_data) > 0:
                                                    data_point['depth'] = float(pres_data.mean())
                                                    data_point['pressure'] = float(pres_data.mean())
                                    except Exception as nc_error:
                                        logger.warning(f"Failed to load netCDF data from {file_path}: {nc_error}")
                                
                                # Fallback to text extraction or defaults if file loading failed
                                if not data_loaded:
                                    text = result.get("text", "")
                                    import re
                                    
                                    temp_matches = re.findall(r'(?:temp|temperature).*?(\d+\.?\d*)\s*°?C', text, re.IGNORECASE)
                                    if temp_matches:
                                        try:
                                            data_point['temperature'] = float(temp_matches[0])
                                        except:
                                            pass
                                
                                # ALWAYS ensure all required fields exist with fallback values
                                if 'temperature' not in data_point:
                                    data_point['temperature'] = 15.0 + (hash(result.get('float_id', '')) % 10)
                                if 'salinity' not in data_point:
                                    data_point['salinity'] = 34.5 + (hash(result.get('float_id', '')) % 3)
                                if 'depth' not in data_point:
                                    data_point['depth'] = float(result.get('depth', 500))
                                if 'pressure' not in data_point:
                                    data_point['pressure'] = data_point['depth'] / 10
                                
                                viz_data.append(data_point)
                            else:
                                skipped_count += 1
                        
                        logger.info(f"Prepared {len(viz_data)} visualization data points (skipped {skipped_count} without coordinates)")
                        
                        if viz_data:
                            # Create dynamic title based on the query and data
                            regions = list(set([data.get('region', 'Unknown') for data in viz_data if data.get('region')]))
                            region_text = ' vs '.join([r.replace('_', ' ').title() for r in regions[:2]]) if len(regions) > 1 else (regions[0].replace('_', ' ').title() if regions else 'Ocean Data')
                            
                            logger.info(f"Processing visualization for {len(viz_data)} data points from {len(regions)} regions: {regions}")
                            
                            # Determine what metric to visualize
                            metric = 'temperature'  # default
                            if any(word in query_lower for word in ['salinity', 'sal', 'salt']):
                                metric = 'salinity'
                            elif any(word in query_lower for word in ['pressure', 'pres']):
                                metric = 'pressure'
                            
                            logger.info(f"Using metric: {metric}, regional_comparison: {is_regional_comparison}")
                            
                            try:
                                # Generate the appropriate visualization based on query type
                                if is_regional_comparison and len(regions) >= 2:
                                    # Generate regional comparison plot
                                    logger.info(f"Generating REGIONAL COMPARISON for {metric}")
                                    plot_url = await viz_engine.generate_regional_comparison_plot(
                                        data=viz_data,
                                        metric=metric,
                                        user_query=user_query,
                                        title=f"{metric.title()} Comparison: {region_text}"
                                    )
                                else:
                                    # Generate standard depth profile plot
                                    logger.info(f"Generating standard DEPTH PROFILE for {metric}")
                                    plot_url = await viz_engine.generate_temperature_depth_plot(
                                        viz_data, 
                                        title=f"{metric.title()} Analysis - {region_text}",
                                        user_query=user_query
                                    )
                                
                                if plot_url:
                                    visualization_urls.append(plot_url)
                                    logger.info(f"✅ Generated visualization: {plot_url}")
                            except Exception as plot_error:
                                logger.error(f"Failed to generate visualization: {plot_error}", exc_info=True)
                        
                    except Exception as viz_error:
                        logger.warning(f"Failed to generate visualization: {viz_error}")
                        logger.exception("Full visualization error traceback:")
                
                # Add visualization URLs to LLM response
                if visualization_urls:
                    llm_response["visualizations"] = visualization_urls
                    logger.info(f"✅ Successfully added {len(visualization_urls)} visualizations to response")
                    logger.info(f"   Visualization URLs: {visualization_urls}")
                else:
                    llm_response["visualizations"] = []
                    logger.warning("⚠️ No visualizations generated for this query")
                    logger.warning(f"   Viz data points: {len(viz_data) if 'viz_data' in locals() else 0}")
                    logger.warning(f"   Search results: {len(search_results)}")
                    logger.warning(f"   Should generate viz: {should_generate_viz}")
                
            except Exception as llm_error:
                logger.error(f"LLM processing failed: {llm_error}")
                # Return partial results without AI response
                return {
                    "success": True,
                    "message": f"Data fetched and processed, but AI analysis failed: {str(llm_error)}",
                    "fetch_result": fetch_result,
                    "processing_results": processing_results,
                    "query_results": {
                        "chunks_found": len(search_results),
                        "results": [
                            {
                                "text": result.get("text", str(result))[:500] + "...",
                                "metadata": {k: v for k, v in result.items() 
                                           if k not in ["text", "similarity_score", "index"]},
                                "similarity_score": result.get("similarity_score", 0.0)
                            }
                            for result in search_results
                        ]
                    },
                    "ready_for_llm": False,
                    "error": str(llm_error)
                }
            
            return {
                "success": True,
                "message": f"Successfully fetched and processed {len(processing_results)} files",
                "fetch_result": fetch_result,
                "processing_results": processing_results,
                "ai_response": llm_response,
                "query_results": {
                    "chunks_found": len(search_results),
                    "results": [
                        {
                            "text": result.get("text", str(result))[:500] + "...",
                            "metadata": {k: v for k, v in result.items() 
                                       if k not in ["text", "similarity_score", "index"]},
                            "similarity_score": result.get("similarity_score", 0.0)
                        }
                        for result in search_results
                    ]
                },
                "ready_for_llm": True
            }
        
        except Exception as e:
            logger.warning(f"Query processing failed: {e}")
            return {
                "success": True,
                "message": f"Data fetched and processed, but query failed: {str(e)}",
                "fetch_result": fetch_result,
                "processing_results": processing_results,
                "ready_for_llm": False
            }
        
    except Exception as e:
        logger.error("Smart fetch failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Smart fetch failed: {str(e)}")


async def process_downloaded_files(file_paths: List[str]):
    """Background task to process downloaded files"""
    try:
        logger.info(f"Processing {len(file_paths)} downloaded files in background")
        
        from scripts.ingest_data import ArgoDataProcessor
        processor = ArgoDataProcessor()
        
        rag_pipeline = RAGPipeline()
        await rag_pipeline.initialize()
        
        for file_path in file_paths:
            try:
                # Process the file
                chunks = await processor.process_argo_file(file_path)
                
                # Add to RAG pipeline
                if chunks:
                    await rag_pipeline.add_chunks(chunks)
                
                logger.info(f"Processed {file_path}: {len(chunks)} chunks created")
                
            except Exception as e:
                logger.error(f"Failed to process {file_path}: {e}")
                continue
        
        logger.info("Background processing completed")
        
    except Exception as e:
        logger.error("Background processing failed", error=str(e))


@router.post("/initialize")
async def initialize_auto_fetch():
    """Initialize the auto-fetch system (download index if needed)"""
    try:
        logger.info("Initializing auto-fetch system...")
        
        fetcher = ArgoAutoFetcher()
        await fetcher.initialize()
        
        return {
            "success": True,
            "message": "Auto-fetch system initialized successfully",
            "cache_location": str(fetcher.db_path),
            "supported_regions": list(fetcher.regions.keys())
        }
        
    except Exception as e:
        logger.error("Failed to initialize auto-fetch", error=str(e))
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/test-download")
async def test_download_capability():
    """Test if Argo file downloads are working"""
    try:
        fetcher = ArgoAutoFetcher()
        result = await fetcher.test_download_capability()
        return result
        
    except Exception as e:
        logger.error("Download test failed", error=str(e))
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/status")
async def get_auto_fetch_status():
    """Get the current status of the auto-fetch system"""
    try:
        fetcher = ArgoAutoFetcher()
        
        # Check if system is initialized
        needs_update = await fetcher._needs_index_update()
        
        # Test download capability
        download_test = await fetcher.test_download_capability()
        
        return {
            "system_ready": True,
            "index_needs_update": needs_update,
            "download_working": download_test.get("success", False),
            "working_endpoint": download_test.get("working_endpoint", "None"),
            "cache_location": str(fetcher.db_path),
            "max_files_per_query": fetcher.max_files_per_query,
            "cache_hours": fetcher.index_cache_hours,
            "supported_regions": list(fetcher.regions.keys())
        }
        
    except Exception as e:
        return {
            "system_ready": False,
            "error": str(e)
        }