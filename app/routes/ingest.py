"""
Data Ingestion Routes for SeaSense API
Endpoints for ingesting and processing Argo oceanographic data
"""

import os
from typing import List, Dict, Any, Optional
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, Request, UploadFile, File
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.util import get_remote_address
import structlog

from app.services.rag_pipeline import RAGPipeline

logger = structlog.get_logger()
limiter = Limiter(key_func=get_remote_address)

router = APIRouter()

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


class IngestStatusResponse(BaseModel):
    """Response model for ingestion status"""
    status: str = Field(..., description="Ingestion status")
    total_files: int = Field(..., description="Total files processed")
    total_chunks: int = Field(..., description="Total chunks created")
    processing_time: float = Field(..., description="Processing time in seconds")
    errors: List[str] = Field(..., description="Any errors encountered")


class DataStats(BaseModel):
    """Model for data statistics"""
    total_chunks: int
    unique_floats: int
    date_range: Optional[Dict[str, str]]
    parameters_available: List[str]


@router.post("/ingest/local")
@limiter.limit("2/hour")  # Limited to prevent abuse
async def ingest_local_data(
    request: Request,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline_local)
):
    """
    Ingest Argo data from local files in the data/argo_raw directory
    """
    logger.info("Starting local data ingestion")
    
    try:
        import time
        start_time = time.time()
        
        # Import the ingestion script functionality
        from scripts.ingest_data import ArgoDataProcessor
        
        # Initialize processor
        processor = ArgoDataProcessor()
        
        # Check if raw data directory exists and has files
        raw_data_dir = Path(os.getenv("ARGO_RAW_DIR", "./data/argo_raw"))
        
        if not raw_data_dir.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Raw data directory not found: {raw_data_dir}"
            )
        
        # Find .nc files
        nc_files = list(raw_data_dir.glob("*.nc"))
        
        if not nc_files:
            raise HTTPException(
                status_code=404,
                detail="No .nc files found in the raw data directory. Please add Argo data files."
            )
        
        # Process files and generate chunks
        all_chunks = []
        errors = []
        
        for nc_file in nc_files:
            try:
                logger.info(f"Processing file: {nc_file.name}")
                chunks = await processor.process_argo_file(str(nc_file))
                all_chunks.extend(chunks)
                
            except Exception as e:
                error_msg = f"Failed to process {nc_file.name}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        if not all_chunks:
            raise HTTPException(
                status_code=400,
                detail="No valid data chunks could be extracted from the files"
            )
        
        # Add chunks to RAG pipeline
        await rag_pipeline.add_chunks(all_chunks)
        
        processing_time = time.time() - start_time
        
        logger.info(f"Ingestion completed: {len(all_chunks)} chunks from {len(nc_files)} files")
        
        return IngestStatusResponse(
            status="completed",
            total_files=len(nc_files),
            total_chunks=len(all_chunks),
            processing_time=processing_time,
            errors=errors
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Data ingestion failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Data ingestion failed: {str(e)}")


@router.post("/ingest/upload")
@limiter.limit("5/hour")
async def upload_and_ingest(
    request: Request,
    files: List[UploadFile] = File(...),
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline_local)
):
    """
    Upload and ingest Argo .nc files
    """
    logger.info(f"Uploading and ingesting {len(files)} files")
    
    try:
        import time
        import shutil
        start_time = time.time()
        
        # Validate file types
        for file in files:
            if not file.filename.endswith('.nc'):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid file type: {file.filename}. Only .nc files are supported."
                )
        
        # Save uploaded files
        raw_data_dir = Path(os.getenv("ARGO_RAW_DIR", "./data/argo_raw"))
        raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        saved_files = []
        for file in files:
            file_path = raw_data_dir / file.filename
            
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            saved_files.append(file_path)
            logger.info(f"Saved uploaded file: {file.filename}")
        
        # Process the uploaded files
        from scripts.ingest_data import ArgoDataProcessor
        processor = ArgoDataProcessor()
        
        all_chunks = []
        errors = []
        
        for file_path in saved_files:
            try:
                chunks = await processor.process_argo_file(str(file_path))
                all_chunks.extend(chunks)
                
            except Exception as e:
                error_msg = f"Failed to process {file_path.name}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        if all_chunks:
            # Add chunks to RAG pipeline
            await rag_pipeline.add_chunks(all_chunks)
        
        processing_time = time.time() - start_time
        
        return IngestStatusResponse(
            status="completed" if all_chunks else "failed",
            total_files=len(saved_files),
            total_chunks=len(all_chunks),
            processing_time=processing_time,
            errors=errors
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("File upload and ingestion failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Upload and ingestion failed: {str(e)}")


@router.get("/ingest/status")
@limiter.limit("10/minute")
async def get_ingestion_status(
    request: Request,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline_local)
):
    """
    Get current status of the data ingestion system
    """
    logger.info("Getting ingestion status")
    
    try:
        # Get database statistics
        stats = await rag_pipeline.get_database_stats()
        
        # Check raw data directory
        raw_data_dir = Path(os.getenv("ARGO_RAW_DIR", "./data/argo_raw"))
        raw_files = list(raw_data_dir.glob("*.nc")) if raw_data_dir.exists() else []
        
        # Check processed chunks directory
        processed_dir = Path(os.getenv("PROCESSED_CHUNKS_DIR", "./data/processed_chunks"))
        processed_files = list(processed_dir.glob("*.json")) if processed_dir.exists() else []
        
        status_info = {
            "database_stats": stats,
            "raw_files_available": len(raw_files),
            "processed_files": len(processed_files),
            "raw_data_directory": str(raw_data_dir),
            "processed_directory": str(processed_dir),
            "ingestion_ready": len(raw_files) > 0,
            "index_exists": stats.get("index_initialized", False)
        }
        
        # Add file details if available
        if raw_files:
            status_info["raw_files"] = [
                {
                    "filename": f.name,
                    "size_mb": f.stat().st_size / (1024 * 1024),
                    "modified": f.stat().st_mtime
                }
                for f in raw_files[:10]  # Limit to first 10 files
            ]
        
        return status_info
        
    except Exception as e:
        logger.error("Failed to get ingestion status", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get ingestion status")


@router.post("/ingest/rebuild-index")
@limiter.limit("1/day")  # Very limited as this is expensive
async def rebuild_search_index(
    request: Request,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline_local)
):
    """
    Rebuild the FAISS search index from existing chunks
    """
    logger.info("Rebuilding search index")
    
    try:
        await rag_pipeline.rebuild_index()
        
        # Get updated stats
        stats = await rag_pipeline.get_database_stats()
        
        return {
            "status": "completed",
            "message": "Search index rebuilt successfully",
            "new_stats": stats
        }
        
    except Exception as e:
        logger.error("Failed to rebuild index", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to rebuild index: {str(e)}")


@router.delete("/ingest/clear-data")
@limiter.limit("1/day")  # Very limited as this is destructive
async def clear_all_data(
    request: Request,
    confirm: bool = False,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline_local)
):
    """
    Clear all ingested data (WARNING: This is destructive!)
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="This operation requires confirmation. Set confirm=true to proceed."
        )
    
    logger.info("Clearing all ingested data")
    
    try:
        import shutil
        
        # Clear FAISS index directory
        faiss_dir = Path(os.getenv("FAISS_INDEX_DIR", "./data/faiss_index"))
        if faiss_dir.exists():
            shutil.rmtree(faiss_dir)
            faiss_dir.mkdir(parents=True, exist_ok=True)
        
        # Clear processed chunks directory
        processed_dir = Path(os.getenv("PROCESSED_CHUNKS_DIR", "./data/processed_chunks"))
        if processed_dir.exists():
            shutil.rmtree(processed_dir)
            processed_dir.mkdir(parents=True, exist_ok=True)
        
        # Reinitialize RAG pipeline
        await rag_pipeline.initialize()
        
        logger.info("All data cleared successfully")
        
        return {
            "status": "completed",
            "message": "All ingested data has been cleared",
            "warning": "This operation cannot be undone"
        }
        
    except Exception as e:
        logger.error("Failed to clear data", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to clear data: {str(e)}")


@router.get("/ingest/sample-data")
@limiter.limit("5/minute")
async def get_sample_data(
    request: Request,
    limit: int = 5,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline_local)
):
    """
    Get sample chunks to understand the data format
    """
    logger.info("Getting sample data")
    
    try:
        # Get some sample chunks
        sample_chunks = await rag_pipeline.retrieve_relevant_chunks(
            query="ocean temperature salinity depth",
            top_k=limit
        )
        
        if not sample_chunks:
            return {
                "message": "No data available. Please ingest some Argo data first.",
                "sample_chunks": []
            }
        
        # Format sample data for display
        formatted_samples = []
        for chunk in sample_chunks:
            formatted_samples.append({
                "float_id": chunk.get("float_id", "N/A"),
                "date_range": f"{chunk.get('start_date', 'N/A')} to {chunk.get('end_date', 'N/A')}",
                "text_preview": chunk.get("text", "")[:200] + "...",
                "metadata_keys": list(chunk.keys()),
                "similarity_score": chunk.get("similarity_score", 0.0)
            })
        
        return {
            "total_samples": len(formatted_samples),
            "sample_chunks": formatted_samples,
            "message": f"Showing {len(formatted_samples)} sample data chunks"
        }
        
    except Exception as e:
        logger.error("Failed to get sample data", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve sample data")