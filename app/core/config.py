"""
Centralized Configuration Management
All application settings in one place with type safety
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings:
    """Application settings with type safety and defaults"""
    
    # Server Configuration
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # API Keys
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    
    # LLM Configuration (Optimized)
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "600"))  # Optimized: Brief responses only
    
    # RAG Configuration - Optimized
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    MAX_RETRIEVAL_CHUNKS: int = int(os.getenv("MAX_RETRIEVAL_CHUNKS", "16"))  # Fixed to 16 for optimal performance
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "512"))
    MAX_TOKENS_PER_QUERY: int = int(os.getenv("MAX_TOKENS_PER_QUERY", "800"))
    
    # FAISS Optimization - Product Quantization
    USE_PQ_INDEX: bool = os.getenv("USE_PQ_INDEX", "True").lower() == "true"
    PQ_SUBQUANTIZERS: int = int(os.getenv("PQ_SUBQUANTIZERS", "8"))  # Number of sub-quantizers
    PQ_NBITS: int = int(os.getenv("PQ_NBITS", "8"))  # Bits per subquantizer
    
    # Performance Configuration
    CHUNK_TEXT_LIMIT: int = int(os.getenv("CHUNK_TEXT_LIMIT", "300"))  # Optimized: limit chunk text
    ENABLE_QUERY_CACHE: bool = os.getenv("ENABLE_QUERY_CACHE", "True").lower() == "true"
    CACHE_TTL_SECONDS: int = int(os.getenv("CACHE_TTL_SECONDS", "3600"))  # 1 hour
    
    # Rate Limiting
    RATE_LIMIT_CALLS: int = int(os.getenv("RATE_LIMIT_CALLS", "100"))
    RATE_LIMIT_PERIOD: int = int(os.getenv("RATE_LIMIT_PERIOD", "3600"))
    
    # Cache Configuration
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    USE_REDIS_CACHE: bool = os.getenv("USE_REDIS_CACHE", "False").lower() == "true"
    
    # Data Storage Paths
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    DATA_DIR: Path = BASE_DIR / os.getenv("DATA_DIR", "data")
    ARGO_RAW_DIR: Path = BASE_DIR / os.getenv("ARGO_RAW_DIR", "data/argo_raw")
    PROCESSED_CHUNKS_DIR: Path = BASE_DIR / os.getenv("PROCESSED_CHUNKS_DIR", "data/processed_chunks")
    FAISS_INDEX_DIR: Path = BASE_DIR / os.getenv("FAISS_INDEX_DIR", "data/faiss_index")
    PLOTS_DIR: Path = BASE_DIR / os.getenv("PLOTS_DIR", "data/plots")
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data/metadata.db")
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here-change-this-in-production")
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "json")
    
    def validate(self) -> bool:
        """Validate critical settings"""
        if not self.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required")
        
        if not self.OPENAI_API_KEY.startswith("sk-"):
            raise ValueError("OPENAI_API_KEY appears to be invalid")
        
        # Create directories if they don't exist
        for path in [self.DATA_DIR, self.ARGO_RAW_DIR, self.PROCESSED_CHUNKS_DIR, 
                     self.FAISS_INDEX_DIR, self.PLOTS_DIR]:
            path.mkdir(parents=True, exist_ok=True)
        
        return True
    
    def get_path(self, path_name: str) -> Path:
        """Get a path by name"""
        paths = {
            "data": self.DATA_DIR,
            "argo_raw": self.ARGO_RAW_DIR,
            "processed_chunks": self.PROCESSED_CHUNKS_DIR,
            "faiss_index": self.FAISS_INDEX_DIR,
            "plots": self.PLOTS_DIR,
        }
        return paths.get(path_name, self.DATA_DIR)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    settings = Settings()
    try:
        settings.validate()
    except ValueError as e:
        print(f"⚠️  Configuration warning: {e}")
    return settings
