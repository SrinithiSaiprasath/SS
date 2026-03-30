"""
Dependency Injection Container
Manages singleton instances of services to avoid duplicate initialization
"""

from typing import Optional
import structlog
from fastapi import HTTPException

from app.services.rag_pipeline import RAGPipeline
from app.services.llm_client import LLMClient
from app.services.cache_manager import CacheManager
from app.core.config import get_settings

logger = structlog.get_logger()

# Singleton instances (lazy-loaded)
_rag_pipeline: Optional[RAGPipeline] = None
_llm_client: Optional[LLMClient] = None
_cache_manager: Optional[CacheManager] = None


async def get_rag_pipeline() -> RAGPipeline:
    """
    Get or create RAG pipeline singleton
    Thread-safe lazy initialization
    """
    global _rag_pipeline
    
    if _rag_pipeline is None:
        logger.info("Initializing RAG pipeline singleton...")
        try:
            _rag_pipeline = RAGPipeline()
            await _rag_pipeline.initialize()
            logger.info("RAG pipeline initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize RAG pipeline: {e}", exc_info=True)
            raise HTTPException(
                status_code=503,
                detail=f"RAG pipeline initialization failed: {str(e)}"
            )
    
    # Verify embedding model is loaded
    if _rag_pipeline.embedding_model is None:
        logger.error("RAG pipeline exists but embedding model is None")
        raise HTTPException(
            status_code=503,
            detail="RAG pipeline embedding model not initialized"
        )
    
    return _rag_pipeline


async def get_llm_client() -> LLMClient:
    """
    Get or create LLM client singleton
    Reuses OpenAI connection for efficiency
    """
    global _llm_client
    
    if _llm_client is None:
        logger.info("Initializing LLM client singleton...")
        try:
            _llm_client = LLMClient()
            logger.info("LLM client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize LLM client: {e}", exc_info=True)
            raise HTTPException(
                status_code=503,
                detail=f"LLM client initialization failed: {str(e)}"
            )
    
    return _llm_client


async def get_cache_manager() -> CacheManager:
    """
    Get or create cache manager singleton
    Manages query caching for performance
    """
    global _cache_manager
    
    if _cache_manager is None:
        logger.info("Initializing cache manager singleton...")
        try:
            _cache_manager = CacheManager()
            await _cache_manager.initialize()
            logger.info("Cache manager initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize cache manager: {e}")
            raise HTTPException(
                status_code=503,
                detail=f"Cache manager initialization failed: {str(e)}"
            )
    
    return _cache_manager


async def cleanup_dependencies():
    """
    Clean up all singleton instances
    Call this on application shutdown
    """
    global _rag_pipeline, _llm_client, _cache_manager
    
    logger.info("Cleaning up dependencies...")
    
    if _cache_manager:
        try:
            await _cache_manager.close()
        except Exception as e:
            logger.error(f"Error closing cache manager: {e}")
    
    if _rag_pipeline:
        try:
            await _rag_pipeline.close()
        except Exception as e:
            logger.error(f"Error closing RAG pipeline: {e}")
    
    if _llm_client and hasattr(_llm_client, 'client'):
        try:
            await _llm_client.client.close()
        except Exception as e:
            logger.error(f"Error closing LLM client: {e}")
    
    # Reset singletons
    _rag_pipeline = None
    _llm_client = None
    _cache_manager = None
    
    logger.info("Dependencies cleaned up successfully")


def reset_dependencies():
    """
    Force reset all singletons (useful for testing)
    """
    global _rag_pipeline, _llm_client, _cache_manager
    _rag_pipeline = None
    _llm_client = None
    _cache_manager = None
