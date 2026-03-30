

import os
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
import structlog
from dotenv import load_dotenv

from app.routes import query, visualize, ingest, auto_fetch
from app.core.config import get_settings
from app.core.dependencies import (
    get_rag_pipeline,
    get_cache_manager,
    cleanup_dependencies
)
from app.utils.data_loader import ensure_data_directories

# Load environment variables
load_dotenv()

# Get settings
settings = get_settings()

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.JSONRenderer() if settings.LOG_FORMAT == "json" else structlog.dev.ConsoleRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Rate limiting
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events (REFACTORED: Using dependency cleanup)"""
    
    logger.info("Starting SeaSense backend...")
    
    try:
        # Ensure data directories exist
        ensure_data_directories()
        
        logger.info("SeaSense backend started successfully! Services will be initialized on first use.")
        
        yield
        
    except Exception as e:
        logger.error("Failed to start SeaSense backend", error=str(e), exc_info=True)
        raise
    finally:
        # REFACTORED: Cleanup using dependency manager
        logger.info("Shutting down SeaSense backend...")
        await cleanup_dependencies()


# Create FastAPI app
app = FastAPI(
    title="SeaSense API",
    description="AI-powered Querying of Argo Ocean Data using RAG and GPT-4o-mini",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add rate limiting middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS middleware (REFACTORED: Using settings)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.DEBUG else ["http://localhost:3000", "http://localhost:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted host middleware (REFACTORED: Using settings)
if not settings.DEBUG:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "*.yourdomain.com"]
    )

# Mount static files (for plots) - REFACTORED: Using settings
plots_dir = Path(settings.PLOTS_DIR)
plots_dir.mkdir(parents=True, exist_ok=True)
# Ensure we use absolute path for static file serving
plots_dir = plots_dir.resolve()
logger.info(f"Mounting static files from directory: {plots_dir}")
app.mount("/static/plots", StaticFiles(directory=str(plots_dir)), name="plots")
logger.info("Static files mounted at /static/plots")


@app.get("/debug/plots")
async def debug_plots():
    """Debug endpoint to list available plots"""
    try:
        plot_files = list(plots_dir.glob("*.png"))
        return {
            "plots_directory": str(plots_dir),
            "plot_files": [f.name for f in plot_files],
            "total_files": len(plot_files)
        }
    except Exception as e:
        return {"error": str(e)}


# REFACTORED: Dependencies now imported from app.core.dependencies
# No need to redefine get_rag_pipeline and get_cache_manager here


# Health check endpoint
@app.get("/health")
@limiter.limit("10/minute")
async def health_check(request: Request, rag=Depends(get_rag_pipeline), cache=Depends(get_cache_manager)):
    """Health check endpoint (REFACTORED: Using dependency injection)"""
    return {
        "status": "healthy",
        "service": "SeaSense API",
        "version": "1.0.0",
        "rag_pipeline": "ready" if rag else "not_initialized",
        "cache_manager": "ready" if cache else "not_initialized"
    }


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Welcome to SeaSense API",
        "description": "AI-powered Querying of Argo Ocean Data",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


# Include routers
app.include_router(
    query.router,
    prefix="/api/v1",
    tags=["query"],
    dependencies=[Depends(get_rag_pipeline), Depends(get_cache_manager)]
)

app.include_router(
    visualize.router,
    prefix="/api/v1",
    tags=["visualization"],
    dependencies=[Depends(get_rag_pipeline)]
)

app.include_router(
    ingest.router,
    prefix="/api/v1",
    tags=["data ingestion"],
    dependencies=[Depends(get_rag_pipeline)]
)

app.include_router(
    auto_fetch.router,
    prefix="/api/v1",
    tags=["auto fetch"],
    dependencies=[]
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        "Unhandled exception",
        path=request.url.path,
        method=request.method,
        error=str(exc)
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred. Please try again later."
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("DEBUG", "True").lower() == "true"
    
    logger.info(f"Starting SeaSense server on {host}:{port}")
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=debug,
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )