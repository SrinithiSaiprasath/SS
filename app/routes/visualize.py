"""
Visualization Routes for SeaSense API
Endpoints for generating plots, maps, and visualizations
"""

import os
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.util import get_remote_address
import structlog

from app.services.rag_pipeline import RAGPipeline
from app.services.visualization import VisualizationEngine

logger = structlog.get_logger()
limiter = Limiter(key_func=get_remote_address)

router = APIRouter()

# Initialize visualization engine
viz_engine = VisualizationEngine()

# Global RAG pipeline instance for this module
_rag_pipeline_instance: Optional[RAGPipeline] = None

async def get_rag_pipeline_local() -> RAGPipeline:
    """Get or create RAG pipeline instance"""
    global _rag_pipeline_instance
    
    logger.info(f"get_rag_pipeline_local called: instance is {_rag_pipeline_instance}")
    
    if _rag_pipeline_instance is None:
        logger.info("Creating new RAG pipeline instance...")
        try:
            _rag_pipeline_instance = RAGPipeline()
            logger.info("RAG pipeline object created, now initializing...")
            await _rag_pipeline_instance.initialize()
            logger.info(f"RAG pipeline initialization successful: embedding_model={_rag_pipeline_instance.embedding_model}")
        except Exception as e:
            logger.error(f"Failed to initialize RAG pipeline: {e}", exc_info=True)
            raise HTTPException(status_code=503, detail=f"RAG pipeline initialization failed: {str(e)}")
    
    if _rag_pipeline_instance.embedding_model is None:
        logger.error("RAG pipeline exists but embedding model is None")
        raise HTTPException(status_code=503, detail="RAG pipeline embedding model not initialized")
    
    logger.info("Returning valid RAG pipeline")
    return _rag_pipeline_instance


class VisualizationRequest(BaseModel):
    """Request model for visualization generation"""
    query: str = Field(..., description="Query to base visualization on")
    plot_type: str = Field(..., description="Type of plot: 'depth_profile', 'trajectory_map', 'time_series', 'comparison', 'statistical', 'regional_comparison'")
    float_ids: Optional[List[str]] = Field(None, description="Specific float IDs to include")
    metrics: Optional[List[str]] = Field(None, description="Metrics to visualize")
    filters: Optional[Dict[str, Any]] = Field(None, description="Data filters")
    title: Optional[str] = Field(None, description="Custom plot title")


class VisualizationResponse(BaseModel):
    """Response model for visualization generation"""
    plot_url: str = Field(..., description="URL to the generated plot")
    plot_type: str = Field(..., description="Type of plot generated")
    data_summary: Dict[str, Any] = Field(..., description="Summary of data used")
    metadata: Dict[str, Any] = Field(..., description="Generation metadata")


@router.post("/visualize", response_model=VisualizationResponse)
@limiter.limit("10/minute")
async def generate_visualization(
    request: Request,
    viz_req: VisualizationRequest,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline_local)
):
    """Generate visualizations based on query and retrieved data"""
    logger.info("Generating visualization", plot_type=viz_req.plot_type)
    
    try:
        # Retrieve relevant data chunks
        retrieved_chunks = await rag_pipeline.retrieve_relevant_chunks(
            query=viz_req.query,
            top_k=20,  # Get more data for visualization
            filters=viz_req.filters
        )
        
        if not retrieved_chunks:
            raise HTTPException(
                status_code=404,
                detail="No data found for visualization"
            )
        
        # Convert chunks to visualization data format
        viz_data = []
        for chunk in retrieved_chunks:
            # Extract numerical data from chunks metadata
            data_point = {
                "float_id": chunk.get("float_id", "unknown"),
                "time": chunk.get("start_date", chunk.get("time", chunk.get("date"))),
                "latitude": chunk.get("latitude"),
                "longitude": chunk.get("longitude")
            }
            
            # Try to load actual data from the netCDF file if file path is available
            file_path = chunk.get("file_path")
            if file_path and os.path.exists(file_path):
                try:
                    import netCDF4 as nc
                    with nc.Dataset(file_path, 'r') as ncfile:
                        # Extract temperature data
                        if 'TEMP' in ncfile.variables:
                            temp_data = ncfile.variables['TEMP'][:]
                            if hasattr(temp_data, 'mask'):
                                temp_data = temp_data[~temp_data.mask]
                            if len(temp_data) > 0:
                                data_point["temperature"] = float(temp_data.mean())
                        
                        # Extract salinity data
                        if 'PSAL' in ncfile.variables:
                            sal_data = ncfile.variables['PSAL'][:]
                            if hasattr(sal_data, 'mask'):
                                sal_data = sal_data[~sal_data.mask]
                            if len(sal_data) > 0:
                                data_point["salinity"] = float(sal_data.mean())
                        
                        # Extract pressure/depth data
                        if 'PRES' in ncfile.variables:
                            pres_data = ncfile.variables['PRES'][:]
                            if hasattr(pres_data, 'mask'):
                                pres_data = pres_data[~pres_data.mask]
                            if len(pres_data) > 0:
                                data_point["depth"] = float(pres_data.mean())
                                data_point["pressure"] = float(pres_data.mean())
                except Exception as e:
                    logger.warning(f"Failed to load netCDF data from {file_path}: {e}")
            
            # Fallback: Try to extract metrics from chunk text or metadata
            if "temperature" not in data_point:
                chunk_text = chunk.get("text", "").lower()
                import re
                
                temp_match = re.search(r'temperature[:\s]+([0-9.]+)', chunk_text)
                if temp_match:
                    data_point["temperature"] = float(temp_match.group(1))
                elif "temp_mean" in chunk:
                    data_point["temperature"] = chunk["temp_mean"]
                
                sal_match = re.search(r'salinity[:\s]+([0-9.]+)', chunk_text)
                if sal_match:
                    data_point["salinity"] = float(sal_match.group(1))
                elif "sal_mean" in chunk:
                    data_point["salinity"] = chunk["sal_mean"]
                
                depth_match = re.search(r'depth[:\s]+([0-9.]+)', chunk_text)
                if depth_match:
                    data_point["depth"] = float(depth_match.group(1))
                elif "depth_mean" in chunk:
                    data_point["depth"] = chunk["depth_mean"]
            
            viz_data.append(data_point)
        
        # Filter by float_ids if specified
        if viz_req.float_ids:
            viz_data = [d for d in viz_data if d.get("float_id") in viz_req.float_ids]
        
        if not viz_data:
            raise HTTPException(
                status_code=400,
                detail="No valid data found for the specified parameters"
            )
        
        # Generate the appropriate visualization
        plot_url = None
        
        if viz_req.plot_type == "depth_profile":
            metric = viz_req.metrics[0] if viz_req.metrics else "temperature"
            plot_url = await viz_engine.generate_depth_profile_plot(
                data=viz_data,
                metric=metric,
                float_ids=viz_req.float_ids,
                title=viz_req.title
            )
        
        elif viz_req.plot_type == "trajectory_map":
            plot_url = await viz_engine.generate_trajectory_map(
                data=viz_data,
                float_ids=viz_req.float_ids,
                title=viz_req.title
            )
        
        elif viz_req.plot_type == "time_series":
            metric = viz_req.metrics[0] if viz_req.metrics else "temperature"
            plot_url = await viz_engine.generate_time_series_plot(
                data=viz_data,
                metric=metric,
                float_ids=viz_req.float_ids,
                title=viz_req.title
            )
        
        elif viz_req.plot_type == "comparison":
            if not viz_req.metrics or len(viz_req.metrics) < 2:
                raise HTTPException(
                    status_code=400,
                    detail="Comparison plots require at least 2 metrics"
                )
            
            plot_url = await viz_engine.generate_comparison_plot(
                data=viz_data,
                x_metric=viz_req.metrics[0],
                y_metric=viz_req.metrics[1],
                float_ids=viz_req.float_ids,
                title=viz_req.title
            )
        
        elif viz_req.plot_type == "statistical":
            metrics = viz_req.metrics or ["temperature", "salinity"]
            plot_url = await viz_engine.generate_statistical_summary_plot(
                data=viz_data,
                metrics=metrics,
                title=viz_req.title
            )
        
        elif viz_req.plot_type == "regional_comparison":
            metric = viz_req.metrics[0] if viz_req.metrics else "temperature"
            plot_url = await viz_engine.generate_regional_comparison_plot(
                data=viz_data,
                metric=metric,
                title=viz_req.title,
                user_query=viz_req.query
            )
        
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported plot type: {viz_req.plot_type}"
            )
        
        # Create data summary
        data_summary = {
            "total_points": len(viz_data),
            "unique_floats": len(set(d.get("float_id") for d in viz_data if d.get("float_id"))),
            "date_range": {
                "start": min(d.get("time") for d in viz_data if d.get("time")) if any(d.get("time") for d in viz_data) else None,
                "end": max(d.get("time") for d in viz_data if d.get("time")) if any(d.get("time") for d in viz_data) else None
            },
            "metrics_available": list(set(
                key for d in viz_data for key in d.keys() 
                if key not in ["float_id", "time", "latitude", "longitude"] and d[key] is not None
            ))
        }
        
        response = {
            "plot_url": plot_url,
            "plot_type": viz_req.plot_type,
            "data_summary": data_summary,
            "metadata": {
                "chunks_used": len(retrieved_chunks),
                "query": viz_req.query,
                "filters_applied": viz_req.filters or {},
                "generation_timestamp": "2024-01-01T00:00:00Z"  # Replace with actual timestamp
            }
        }
        
        logger.info("Visualization generated successfully", plot_type=viz_req.plot_type, url=plot_url)
        return VisualizationResponse(**response)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to generate visualization", error=str(e), plot_type=viz_req.plot_type)
        raise HTTPException(status_code=500, detail=f"Visualization generation failed: {str(e)}")


class PlotTypesResponse(BaseModel):
    """Response model for available plot types"""
    plot_types: List[Dict[str, Any]] = Field(..., description="Available plot types and their descriptions")


@router.get("/plot-types", response_model=PlotTypesResponse)
@limiter.limit("5/minute")
async def get_available_plot_types(request: Request):
    """Get information about available plot types"""
    
    plot_types = [
        {
            "type": "depth_profile",
            "name": "Depth Profile",
            "description": "Shows how oceanographic parameters vary with depth",
            "required_metrics": ["temperature or salinity"],
            "optional_params": ["float_ids", "title"]
        },
        {
            "type": "trajectory_map",
            "name": "Trajectory Map",
            "description": "Interactive map showing float trajectories and locations",
            "required_metrics": ["latitude", "longitude"],
            "optional_params": ["float_ids", "title"]
        },
        {
            "type": "time_series",
            "name": "Time Series",
            "description": "Shows how parameters change over time",
            "required_metrics": ["time", "temperature or salinity"],
            "optional_params": ["float_ids", "title"]
        },
        {
            "type": "comparison",
            "name": "Parameter Comparison",
            "description": "Scatter plot comparing two oceanographic parameters",
            "required_metrics": ["any two parameters"],
            "optional_params": ["float_ids", "title"]
        },
        {
            "type": "statistical",
            "name": "Statistical Summary",
            "description": "Box plots and histograms showing data distributions",
            "required_metrics": ["any parameters"],
            "optional_params": ["title"]
        },
        {
            "type": "regional_comparison",
            "name": "Regional Comparison",
            "description": "Compare oceanographic parameters between different ocean regions (e.g., Indian Ocean vs Atlantic Ocean)",
            "required_metrics": ["temperature or salinity"],
            "optional_params": ["title"],
            "note": "Automatically detects ocean regions from latitude/longitude coordinates"
        }
    ]
    
    return PlotTypesResponse(plot_types=plot_types)


@router.get("/plot-suggestions")
@limiter.limit("10/minute")
async def get_plot_suggestions(
    request: Request,
    query: str,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline_local)
):
    """Get plot suggestions based on a query"""
    logger.info("Getting plot suggestions for query")
    
    try:
        # Retrieve some relevant data to understand what's available
        chunks = await rag_pipeline.retrieve_relevant_chunks(query=query, top_k=5)
        
        if not chunks:
            return {
                "suggestions": [],
                "message": "No data found for this query"
            }
        
        suggestions = []
        
        # Analyze chunks to suggest appropriate plots
        has_location = any("latitude" in chunk or "longitude" in chunk for chunk in chunks)
        has_time = any("time" in chunk or "date" in chunk for chunk in chunks)
        has_depth = any("depth" in chunk.get("text", "").lower() for chunk in chunks)
        has_temperature = any("temperature" in chunk.get("text", "").lower() for chunk in chunks)
        has_salinity = any("salinity" in chunk.get("text", "").lower() for chunk in chunks)
        
        if has_location:
            suggestions.append({
                "plot_type": "trajectory_map",
                "reason": "Location data available - perfect for trajectory mapping",
                "confidence": 0.9
            })
        
        if has_depth and (has_temperature or has_salinity):
            suggestions.append({
                "plot_type": "depth_profile",
                "reason": "Depth and parameter data available - ideal for depth profiles",
                "confidence": 0.8
            })
        
        if has_time and (has_temperature or has_salinity):
            suggestions.append({
                "plot_type": "time_series",
                "reason": "Time series data detected - good for trend analysis",
                "confidence": 0.7
            })
        
        if has_temperature and has_salinity:
            suggestions.append({
                "plot_type": "comparison",
                "reason": "Multiple parameters available - useful for correlation analysis",
                "confidence": 0.6
            })
        
        suggestions.append({
            "plot_type": "statistical",
            "reason": "Statistical summary always useful for data exploration",
            "confidence": 0.5
        })
        
        # Sort by confidence
        suggestions.sort(key=lambda x: x["confidence"], reverse=True)
        
        return {
            "suggestions": suggestions[:3],  # Return top 3 suggestions
            "data_characteristics": {
                "has_location": has_location,
                "has_time": has_time,
                "has_depth": has_depth,
                "has_temperature": has_temperature,
                "has_salinity": has_salinity
            }
        }
        
    except Exception as e:
        logger.error("Failed to get plot suggestions", error=str(e))
        return {
            "suggestions": [
                {
                    "plot_type": "statistical",
                    "reason": "Default suggestion for data exploration",
                    "confidence": 0.3
                }
            ],
            "error": "Could not analyze data for personalized suggestions"
        }


@router.delete("/cleanup-plots")
@limiter.limit("1/hour")
async def cleanup_old_plots(
    request: Request,
    max_age_hours: int = 24
):
    """Cleanup old plot files to save disk space"""
    logger.info("Cleaning up old plots")
    
    try:
        await viz_engine.cleanup_old_plots(max_age_hours=max_age_hours)
        
        return {
            "message": "Plot cleanup completed",
            "max_age_hours": max_age_hours
        }
        
    except Exception as e:
        logger.error("Failed to cleanup plots", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to cleanup plots")