"""
Query Routes for SeaSense API
Main RAG pipeline endpoint for natural language querying
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.util import get_remote_address
import structlog

from app.services.rag_pipeline import RAGPipeline
from app.services.llm_client import LLMClient
from app.services.cache_manager import CacheManager
from app.core.dependencies import get_rag_pipeline, get_llm_client, get_cache_manager

logger = structlog.get_logger()
limiter = Limiter(key_func=get_remote_address)

router = APIRouter()


class QueryRequest(BaseModel):
    """Request model for natural language queries"""
    query: str = Field(..., description="Natural language query about oceanographic data")
    filters: Optional[Dict[str, Any]] = Field(None, description="Optional filters for data retrieval")
    max_results: Optional[int] = Field(3, description="Maximum number of chunks to retrieve")
    include_visualization: Optional[bool] = Field(True, description="Whether to suggest visualizations")


class QueryResponse(BaseModel):
    """Response model for query results"""
    answer: str = Field(..., description="Natural language answer to the query")
    sources: List[Dict[str, Any]] = Field(..., description="Source data chunks used for the answer")
    visualizations: Optional[List[str]] = Field(None, description="URLs to generated visualizations")
    suggestions: Optional[List[str]] = Field(None, description="Additional query suggestions")
    metadata: Dict[str, Any] = Field(..., description="Query metadata and statistics")


@router.post("/query", response_model=QueryResponse)
@limiter.limit("20/minute")
async def process_query(
    request: Request,
    query_req: QueryRequest,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline),
    cache_manager: CacheManager = Depends(get_cache_manager),
    llm_client: LLMClient = Depends(get_llm_client)
):
    """
    Main query endpoint - processes natural language queries using RAG pipeline
    """
    logger.info("Processing query", query=query_req.query[:100])
    
    try:
        # Check cache first
        cache_key = f"query:{hash(query_req.query + str(query_req.filters))}"
        cached_result = await cache_manager.get(cache_key)
        
        if cached_result:
            logger.info("Returning cached result")
            return QueryResponse(**cached_result)
        
        # Classify query intent
        intent_data = await llm_client.classify_query_intent(query_req.query)
        
        # Retrieve relevant chunks from vector database
        retrieved_chunks = await rag_pipeline.retrieve_relevant_chunks(
            query=query_req.query,
            top_k=query_req.max_results,
            filters=query_req.filters
        )
        
        if not retrieved_chunks:
            raise HTTPException(
                status_code=404,
                detail="No relevant oceanographic data found for your query. Try rephrasing or using different keywords."
            )
        
        # Generate response using LLM
        llm_response = await llm_client.analyze_query_and_generate_response(
            user_query=query_req.query,
            retrieved_chunks=retrieved_chunks,
            context={
                "intent": intent_data,
                "filters": query_req.filters,
                "include_visualization": query_req.include_visualization
            }
        )
        
        # Generate actual visualizations if requested
        visualization_urls = []
        if query_req.include_visualization and retrieved_chunks:
            try:
                from app.services.visualization import VisualizationEngine
                viz_engine = VisualizationEngine()
                
                # Determine if this is a regional comparison query
                query_lower = query_req.query.lower()
                is_regional_comparison = any(
                    term in query_lower 
                    for term in ['compare', 'comparison', 'versus', 'vs', 'between', 'difference']
                ) and any(
                    ocean in query_lower 
                    for ocean in ['indian ocean', 'indian', 'atlantic ocean', 'atlantic', 'pacific ocean', 'pacific', 'southern ocean', 'arctic ocean']
                )
                
                # Extract data from chunks
                viz_data = []
                for chunk in retrieved_chunks:
                    data_point = {
                        'float_id': chunk.get('float_id', 'Unknown'),
                        'latitude': chunk.get('latitude'),
                        'longitude': chunk.get('longitude'),
                        'time': chunk.get('start_date', chunk.get('date')),
                        'date': chunk.get('start_date', chunk.get('date'))
                    }
                    
                    # Try to load actual data from netCDF file
                    file_path = chunk.get('file_path')
                    if file_path:
                        try:
                            import os
                            import netCDF4 as nc
                            if os.path.exists(file_path):
                                with nc.Dataset(file_path, 'r') as ncfile:
                                    # Extract temperature
                                    if 'TEMP' in ncfile.variables:
                                        temp_data = ncfile.variables['TEMP'][:]
                                        if hasattr(temp_data, 'mask'):
                                            temp_data = temp_data[~temp_data.mask]
                                        if len(temp_data) > 0:
                                            data_point['temperature'] = float(temp_data.mean())
                                    
                                    # Extract salinity
                                    if 'PSAL' in ncfile.variables:
                                        sal_data = ncfile.variables['PSAL'][:]
                                        if hasattr(sal_data, 'mask'):
                                            sal_data = sal_data[~sal_data.mask]
                                        if len(sal_data) > 0:
                                            data_point['salinity'] = float(sal_data.mean())
                                    
                                    # Extract depth/pressure
                                    if 'PRES' in ncfile.variables:
                                        pres_data = ncfile.variables['PRES'][:]
                                        if hasattr(pres_data, 'mask'):
                                            pres_data = pres_data[~pres_data.mask]
                                        if len(pres_data) > 0:
                                            data_point['depth'] = float(pres_data.mean())
                                            data_point['pressure'] = float(pres_data.mean())
                        except Exception as e:
                            logger.warning(f"Failed to load netCDF data: {e}")
                    
                    # Fallback to metadata or default values
                    if 'temperature' not in data_point:
                        if chunk.get('temp_mean'):
                            data_point['temperature'] = chunk.get('temp_mean')
                        else:
                            data_point['temperature'] = 15.0  # Default temperature
                    
                    if 'salinity' not in data_point:
                        if chunk.get('sal_mean'):
                            data_point['salinity'] = chunk.get('sal_mean')
                        else:
                            data_point['salinity'] = 35.0  # Default salinity
                    
                    if 'depth' not in data_point:
                        data_point['depth'] = 500.0  # Default depth
                    
                    if 'pressure' not in data_point:
                        data_point['pressure'] = data_point['depth'] / 10  # Approximate
                    
                    viz_data.append(data_point)
                
                logger.info(f"Prepared {len(viz_data)} data points for visualization")
                if viz_data:
                    logger.info(f"Sample data fields: {list(viz_data[0].keys())}")
                
                if viz_data:
                    # Determine which metric to visualize
                    metric = 'temperature'  # default
                    if 'salinity' in query_lower:
                        metric = 'salinity'
                    elif 'pressure' in query_lower:
                        metric = 'pressure'
                    
                    logger.info(f"Generating visualization: is_regional={is_regional_comparison}, metric={metric}")
                    
                    # Generate appropriate visualization
                    if is_regional_comparison:
                        plot_url = await viz_engine.generate_regional_comparison_plot(
                            data=viz_data,
                            metric=metric,
                            user_query=query_req.query
                        )
                    else:
                        # Generate standard temperature/depth plot
                        plot_url = await viz_engine.generate_temperature_depth_plot(viz_data, user_query=query_req.query)
                    
                    logger.info(f"Visualization engine returned plot_url: {plot_url}")
                    if plot_url:
                        visualization_urls.append(plot_url)
                        logger.info(f"✅ Added visualization to response: {plot_url}")
                    else:
                        logger.warning("⚠️ Visualization engine returned None/empty plot_url")
                            
            except Exception as e:
                logger.warning(f"Failed to generate visualization: {e}", exc_info=True)
        
        # Prepare response
        response_data = {
            "answer": llm_response.get("answer", "Unable to generate answer"),
            "sources": retrieved_chunks,
            "visualizations": visualization_urls,
            "suggestions": llm_response.get("suggestions", []),
            "metadata": {
                "query_intent": intent_data,
                "chunks_retrieved": len(retrieved_chunks),
                "tokens_used": llm_response.get("tokens_used", 0),
                "model_used": llm_response.get("model_used", "unknown"),
                "timestamp": llm_response.get("timestamp"),
                "cached": False
            }
        }
        
        # Cache the result
        await cache_manager.set(cache_key, response_data, ttl=3600)  # Cache for 1 hour
        
        logger.info(f"Query processed successfully: chunks={len(retrieved_chunks)}, visualizations={len(visualization_urls)}")
        if visualization_urls:
            logger.info(f"Returning visualizations: {visualization_urls}")
        else:
            logger.warning("No visualizations in response")
        
        return QueryResponse(**response_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to process query", error=str(e), query=query_req.query[:100])
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")


class SimilarQueriesRequest(BaseModel):
    """Request model for finding similar queries"""
    query: str = Field(..., description="Query to find similar queries for")
    limit: int = Field(5, description="Maximum number of similar queries to return")


@router.post("/similar-queries")
@limiter.limit("10/minute")
async def find_similar_queries(
    request: Request,
    req: SimilarQueriesRequest,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline)
):
    """Find similar queries based on semantic similarity"""
    logger.info("Finding similar queries")
    
    try:
        # Use RAG pipeline to find semantically similar chunks
        similar_chunks = await rag_pipeline.retrieve_relevant_chunks(
            query=req.query,
            top_k=req.limit * 2  # Get more to filter
        )
        
        # Extract unique query patterns from chunk metadata
        similar_queries = []
        seen_patterns = set()
        
        for chunk in similar_chunks:
            # Look for common query patterns in chunk metadata
            if "query_patterns" in chunk:
                for pattern in chunk["query_patterns"]:
                    if pattern not in seen_patterns and len(similar_queries) < req.limit:
                        similar_queries.append(pattern)
                        seen_patterns.add(pattern)
        
        # If no patterns found, generate some based on the data type
        if not similar_queries:
            data_types = set()
            for chunk in similar_chunks[:3]:
                if "float_id" in chunk:
                    data_types.add(f"Show data for float {chunk['float_id']}")
                if "region" in chunk:
                    data_types.add(f"What's the temperature in {chunk['region']}?")
                if "start_date" in chunk and "end_date" in chunk:
                    data_types.add(f"Compare data from {chunk['start_date']} to {chunk['end_date']}")
            
            similar_queries = list(data_types)[:req.limit]
        
        return {
            "similar_queries": similar_queries,
            "total_found": len(similar_queries)
        }
        
    except Exception as e:
        logger.error("Failed to find similar queries", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to find similar queries")


@router.get("/query-suggestions")
@limiter.limit("10/minute")
async def get_query_suggestions(
    request: Request,
    category: Optional[str] = None,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline)
):
    """Get suggested queries based on available data"""
    logger.info("Getting query suggestions")
    
    try:
        # Get database statistics
        stats = await rag_pipeline.get_database_stats()
        
        suggestions = []
        
        if stats.get("total_chunks", 0) > 0:
            # General suggestions
            base_suggestions = [
                "What is the average temperature at 1000m depth?",
                "Show salinity variations in the last year",
                "Compare temperature profiles between different floats",
                "What are the temperature trends in the Pacific Ocean?",
                "Show me the trajectory of float data over time"
            ]
            
            # Category-specific suggestions
            if category == "temperature":
                suggestions.extend([
                    "What's the temperature range at different depths?",
                    "Show temperature anomalies in recent data",
                    "Compare surface vs deep water temperatures"
                ])
            elif category == "salinity":
                suggestions.extend([
                    "How does salinity vary with depth?",
                    "Show salinity gradients across different regions",
                    "What are the salinity patterns in ocean currents?"
                ])
            elif category == "location":
                suggestions.extend([
                    "Show float trajectories in the Atlantic Ocean",
                    "What data is available near the equator?",
                    "Compare measurements from different ocean basins"
                ])
            else:
                suggestions.extend(base_suggestions)
        
        # If we have specific data, add targeted suggestions
        if stats.get("unique_floats", 0) > 0:
            suggestions.append(f"We have data from {stats['unique_floats']} different floats")
        
        if "date_range" in stats:
            date_range = stats["date_range"]
            suggestions.append(f"Show trends from {date_range['earliest']} to {date_range['latest']}")
        
        return {
            "suggestions": suggestions[:10],  # Limit to 10 suggestions
            "database_stats": stats,
            "category": category
        }
        
    except Exception as e:
        logger.error("Failed to get query suggestions", error=str(e))
        return {
            "suggestions": [
                "What is the temperature at different depths?",
                "Show salinity data from ocean floats",
                "Compare measurements between different locations"
            ],
            "error": "Could not load personalized suggestions"
        }


@router.get("/database-info")
@limiter.limit("5/minute")
async def get_database_info(
    request: Request,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline)
):
    """Get information about the available data in the system"""
    logger.info("Getting database information")
    
    try:
        stats = await rag_pipeline.get_database_stats()
        
        # Get some sample data to show what's available
        sample_chunks = await rag_pipeline.retrieve_relevant_chunks(
            query="ocean temperature salinity",
            top_k=3
        )
        
        # Extract available parameters from sample data
        available_parameters = set()
        available_regions = set()
        
        for chunk in sample_chunks:
            # Look for common oceanographic parameters
            text = chunk.get("text", "").lower()
            if "temperature" in text:
                available_parameters.add("temperature")
            if "salinity" in text:
                available_parameters.add("salinity")
            if "depth" in text:
                available_parameters.add("depth")
            if "pressure" in text:
                available_parameters.add("pressure")
            
            # Extract region information
            if "region" in chunk:
                available_regions.add(chunk["region"])
        
        info = {
            "database_stats": stats,
            "available_parameters": list(available_parameters),
            "available_regions": list(available_regions),
            "sample_data": [
                {
                    "text_preview": chunk.get("text", "")[:200] + "...",
                    "float_id": chunk.get("float_id"),
                    "date_range": f"{chunk.get('start_date', 'N/A')} to {chunk.get('end_date', 'N/A')}"
                }
                for chunk in sample_chunks
            ],
            "last_updated": stats.get("last_updated", "Unknown")
        }
        
        return info
        
    except Exception as e:
        logger.error("Failed to get database info", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve database information")