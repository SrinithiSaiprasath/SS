"""
RAG Pipeline Service for SeaSense
Handles embeddings, vector database operations, and retrieval logic
OPTIMIZED: Added query caching and performance improvements
"""

import os
import json
import pickle
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

import faiss
from sentence_transformers import SentenceTransformer
import structlog

logger = structlog.get_logger()


class RAGPipeline:
    """RAG Pipeline for oceanographic data retrieval and processing"""
    
    def __init__(self):
        self.embedding_model_name = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        self.max_retrieval_chunks = int(os.getenv("MAX_RETRIEVAL_CHUNKS", "16"))
        self.chunk_size = int(os.getenv("CHUNK_SIZE", "512"))
        
        # Product Quantization settings for faster retrieval
        self.use_pq_index = os.getenv("USE_PQ_INDEX", "True").lower() == "true"
        self.pq_subquantizers = int(os.getenv("PQ_SUBQUANTIZERS", "8"))
        self.pq_nbits = int(os.getenv("PQ_NBITS", "8"))
        
        # OPTIMIZED: Query caching
        self.enable_cache = os.getenv("ENABLE_QUERY_CACHE", "True").lower() == "true"
        self.cache_ttl = int(os.getenv("CACHE_TTL_SECONDS", "3600"))  # 1 hour
        self._query_cache: Dict[str, Tuple[List[Dict], datetime]] = {}
        
        # FIXED: Use absolute paths relative to project root
        project_root = Path(__file__).parent.parent.parent  # Go up to floatchat/ dir
        
        # Get paths from env, but convert relative paths to absolute
        faiss_dir = os.getenv("FAISS_INDEX_DIR", str(project_root / "data" / "faiss_index"))
        chunks_dir = os.getenv("PROCESSED_CHUNKS_DIR", str(project_root / "data" / "processed_chunks"))
        
        # Convert to Path and make absolute if relative
        self.faiss_index_dir = Path(faiss_dir)
        if not self.faiss_index_dir.is_absolute():
            self.faiss_index_dir = project_root / self.faiss_index_dir
        
        self.processed_chunks_dir = Path(chunks_dir)
        if not self.processed_chunks_dir.is_absolute():
            self.processed_chunks_dir = project_root / self.processed_chunks_dir
        
        # Components
        self.embedding_model: Optional[SentenceTransformer] = None
        self.faiss_index: Optional[faiss.Index] = None
        self.chunks_metadata: List[Dict[str, Any]] = []
        self.chunk_texts: List[str] = []
        
        # Files
        self.index_file = self.faiss_index_dir / "float_data.index"
        self.metadata_file = self.faiss_index_dir / "chunks_metadata.json"
        self.texts_file = self.faiss_index_dir / "chunk_texts.pkl"
    
    async def initialize(self):
        """Initialize the RAG pipeline"""
        logger.info("Initializing RAG pipeline...")
        
        try:
            # Ensure directories exist
            self.faiss_index_dir.mkdir(parents=True, exist_ok=True)
            self.processed_chunks_dir.mkdir(parents=True, exist_ok=True)
            
            # Load embedding model immediately
            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self.embedding_model = SentenceTransformer(self.embedding_model_name)
            logger.info("Embedding model loaded successfully")
            
            # Load existing index if available
            await self._load_existing_index()
            
            logger.info("RAG pipeline initialized successfully")
            
        except Exception as e:
            logger.error("Failed to initialize RAG pipeline", error=str(e))
            raise
    
    async def _load_existing_index(self):
        """Load existing FAISS index and metadata"""
        if (self.index_file.exists() and 
            self.metadata_file.exists() and 
            self.texts_file.exists()):
            
            logger.info("Loading existing FAISS index...")
            
            try:
                # Load FAISS index
                self.faiss_index = faiss.read_index(str(self.index_file))
                
                # Load metadata
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    self.chunks_metadata = json.load(f)
                
                # Load chunk texts
                with open(self.texts_file, 'rb') as f:
                    self.chunk_texts = pickle.load(f)
                
                logger.info(f"Loaded index with {len(self.chunk_texts)} chunks")
                
            except Exception as e:
                logger.error("Failed to load existing index", error=str(e))
                # Initialize empty index
                await self._initialize_empty_index()
        else:
            logger.info("No existing index found, initializing empty index")
            await self._initialize_empty_index()
    
    async def _initialize_empty_index(self):
        """Initialize empty FAISS index with Product Quantization for speed"""
        # Get embedding dimension
        sample_embedding = self.embedding_model.encode(["sample text"])
        embedding_dim = sample_embedding.shape[1]
        
        if self.use_pq_index and embedding_dim % self.pq_subquantizers == 0:
            # Product Quantization for faster search with minimal accuracy loss
            # PQ divides vectors into subvectors and quantizes each separately
            logger.info(f"Creating PQ index with {self.pq_subquantizers} subquantizers, {self.pq_nbits} bits")
            self.faiss_index = faiss.IndexPQ(embedding_dim, self.pq_subquantizers, self.pq_nbits)
        else:
            # Fallback to flat index if PQ not compatible
            if self.use_pq_index:
                logger.warning(f"PQ disabled: dimension {embedding_dim} not divisible by {self.pq_subquantizers}")
            logger.info("Creating flat IP index (cosine similarity)")
            self.faiss_index = faiss.IndexFlatIP(embedding_dim)
        
        # Initialize empty lists
        self.chunks_metadata = []
        self.chunk_texts = []
        
        logger.info(f"Initialized FAISS index with dimension {embedding_dim}")
    
    async def add_chunks(self, chunks: List[Dict[str, Any]]):
        """Add new chunks to the vector database"""
        if not chunks:
            return
        
        logger.info(f"Adding {len(chunks)} chunks to vector database")
        
        try:
            # Filter out chunks with empty or None text and ensure text is string
            valid_chunks = []
            texts = []
            
            for i, chunk in enumerate(chunks):
                text = chunk.get("text")
                if text is not None and isinstance(text, str) and text.strip():
                    valid_chunks.append(chunk)
                    texts.append(text)
                else:
                    logger.warning(f"Skipping chunk {i} with invalid text: {type(text)}")
            
            if not valid_chunks:
                logger.warning("No valid chunks with text content found")
                return
            
            # Generate embeddings
            logger.info("Generating embeddings...")
            if self.embedding_model is None:
                raise ValueError("Embedding model is not initialized")
            embeddings = self.embedding_model.encode(texts, show_progress_bar=True)
            
            # Normalize embeddings for cosine similarity (important for PQ)
            faiss.normalize_L2(embeddings)
            
            # Train PQ index if needed and not yet trained
            if isinstance(self.faiss_index, faiss.IndexPQ) and not self.faiss_index.is_trained:
                logger.info("Training PQ index...")
                self.faiss_index.train(embeddings.astype(np.float32))
                logger.info("PQ index trained successfully")
            
            # Add to FAISS index
            self.faiss_index.add(embeddings.astype(np.float32))
            
            # Update metadata and texts
            self.chunks_metadata.extend(valid_chunks)
            self.chunk_texts.extend(texts)
            
            # Save updated index
            await self._save_index()
            
            logger.info(f"Successfully added {len(valid_chunks)} chunks")
            
        except Exception as e:
            logger.error("Failed to add chunks", error=str(e))
            raise
    
    async def _save_index(self):
        """Save FAISS index and metadata to disk"""
        try:
            # Save FAISS index
            faiss.write_index(self.faiss_index, str(self.index_file))
            
            # Save metadata
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(self.chunks_metadata, f, indent=2, ensure_ascii=False)
            
            # Save chunk texts (filter out None values)
            valid_texts = [text for text in self.chunk_texts if text is not None and isinstance(text, str)]
            with open(self.texts_file, 'wb') as f:
                pickle.dump(valid_texts, f)
            
            logger.info("Saved FAISS index and metadata")
            
        except Exception as e:
            logger.error("Failed to save index", error=str(e))
            raise
    
    def _hash_query(self, query: str, top_k: int, filters: Optional[Dict] = None) -> str:
        """OPTIMIZED: Generate cache key from query parameters"""
        cache_input = f"{query.lower().strip()}|{top_k}|{json.dumps(filters, sort_keys=True) if filters else 'none'}"
        return hashlib.md5(cache_input.encode()).hexdigest()
    
    def _get_cached_result(self, cache_key: str) -> Optional[List[Dict[str, Any]]]:
        """OPTIMIZED: Get cached result if still valid"""
        if not self.enable_cache:
            return None
        
        if cache_key in self._query_cache:
            result, cached_at = self._query_cache[cache_key]
            age = (datetime.now() - cached_at).total_seconds()
            
            if age < self.cache_ttl:
                logger.debug(f"Cache hit for query (age: {age:.1f}s)")
                return result
            else:
                # Expired, remove from cache
                del self._query_cache[cache_key]
                logger.debug("Cache entry expired, removed")
        
        return None
    
    def _cache_result(self, cache_key: str, result: List[Dict[str, Any]]):
        """OPTIMIZED: Cache the result with timestamp"""
        if not self.enable_cache:
            return
        
        self._query_cache[cache_key] = (result, datetime.now())
        logger.debug(f"Cached result (cache size: {len(self._query_cache)})")
        
        # Clean up old entries if cache is too large
        if len(self._query_cache) > 100:
            # Remove oldest 20% of entries
            sorted_items = sorted(self._query_cache.items(), key=lambda x: x[1][1])
            for key, _ in sorted_items[:20]:
                del self._query_cache[key]
            logger.debug("Cleaned up old cache entries")
    
    async def retrieve_relevant_chunks(
        self, 
        query: str, 
        top_k: Optional[int] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve most relevant chunks for a query (OPTIMIZED with caching)"""
        
        if not self.faiss_index or len(self.chunk_texts) == 0:
            logger.warning("No data in vector database")
            return []
        
        top_k = top_k or self.max_retrieval_chunks
        
        # OPTIMIZED: Check cache first
        cache_key = self._hash_query(query, top_k, filters)
        cached_result = self._get_cached_result(cache_key)
        if cached_result is not None:
            return cached_result
        
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query])
            faiss.normalize_L2(query_embedding)
            
            # Search in FAISS index
            scores, indices = self.faiss_index.search(
                query_embedding.astype(np.float32), 
                min(top_k * 2, len(self.chunk_texts))  # Get more results for filtering
            )
            
            # Collect results
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:  # FAISS returns -1 for invalid indices
                    continue
                
                chunk_data = self.chunks_metadata[idx].copy()
                chunk_data.update({
                    "text": self.chunk_texts[idx],
                    "similarity_score": float(score),
                    "index": int(idx)
                })
                
                # Apply filters if provided
                if filters and not self._matches_filters(chunk_data, filters):
                    continue
                
                results.append(chunk_data)
                
                if len(results) >= top_k:
                    break
            
            # OPTIMIZED: Cache the result
            self._cache_result(cache_key, results)
            
            logger.info(f"Retrieved {len(results)} relevant chunks for query")
            return results
            
        except Exception as e:
            logger.error("Failed to retrieve chunks", error=str(e), query=query)
            return []
    
    def _matches_filters(self, chunk_data: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if chunk matches the provided filters"""
        for key, value in filters.items():
            if key not in chunk_data:
                continue
            
            chunk_value = chunk_data[key]
            
            if isinstance(value, list):
                if chunk_value not in value:
                    return False
            elif isinstance(value, dict):
                # Range filters
                if "min" in value and chunk_value < value["min"]:
                    return False
                if "max" in value and chunk_value > value["max"]:
                    return False
            else:
                if chunk_value != value:
                    return False
        
        return True
    
    async def search_by_metadata(
        self, 
        metadata_filters: Dict[str, Any],
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search chunks by metadata filters only"""
        
        results = []
        for i, chunk_data in enumerate(self.chunks_metadata):
            if self._matches_filters(chunk_data, metadata_filters):
                result = chunk_data.copy()
                result.update({
                    "text": self.chunk_texts[i],
                    "index": i
                })
                results.append(result)
                
                if len(results) >= limit:
                    break
        
        return results
    
    async def get_chunk_by_index(self, index: int) -> Optional[Dict[str, Any]]:
        """Get specific chunk by index"""
        if 0 <= index < len(self.chunks_metadata):
            chunk_data = self.chunks_metadata[index].copy()
            chunk_data.update({
                "text": self.chunk_texts[index],
                "index": index
            })
            return chunk_data
        return None
    
    async def get_database_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector database"""
        if not self.faiss_index:
            return {"total_chunks": 0, "index_initialized": False}
        
        stats = {
            "total_chunks": len(self.chunk_texts),
            "index_initialized": True,
            "embedding_dimension": self.faiss_index.d,
            "embedding_model": self.embedding_model_name
        }
        
        # Add metadata statistics
        if self.chunks_metadata:
            # Count by float_id
            float_ids = [chunk.get("float_id") for chunk in self.chunks_metadata if chunk.get("float_id")]
            stats["unique_floats"] = len(set(float_ids))
            
            # Date ranges
            dates = [chunk.get("start_date") for chunk in self.chunks_metadata if chunk.get("start_date")]
            if dates:
                stats["date_range"] = {
                    "earliest": min(dates),
                    "latest": max(dates)
                }
        
        return stats
    
    async def rebuild_index(self):
        """Rebuild the entire FAISS index with PQ optimization"""
        if not self.chunk_texts:
            logger.warning("No chunks to rebuild index from")
            return
        
        logger.info("Rebuilding FAISS index with PQ optimization...")
        
        try:
            # Filter and generate embeddings for all valid texts
            valid_texts = [text for text in self.chunk_texts if text is not None and isinstance(text, str) and text.strip()]
            if not valid_texts:
                logger.warning("No valid texts found for index rebuild")
                return
            embeddings = self.embedding_model.encode(valid_texts, show_progress_bar=True)
            faiss.normalize_L2(embeddings)
            
            # Create new index with PQ
            embedding_dim = embeddings.shape[1]
            
            if self.use_pq_index and embedding_dim % self.pq_subquantizers == 0:
                logger.info(f"Creating PQ index: {self.pq_subquantizers} subquantizers, {self.pq_nbits} bits")
                self.faiss_index = faiss.IndexPQ(embedding_dim, self.pq_subquantizers, self.pq_nbits)
                
                # Train PQ index
                logger.info("Training PQ index...")
                self.faiss_index.train(embeddings.astype(np.float32))
                logger.info("PQ training complete")
            else:
                if self.use_pq_index:
                    logger.warning(f"PQ disabled: dimension {embedding_dim} not divisible by {self.pq_subquantizers}")
                self.faiss_index = faiss.IndexFlatIP(embedding_dim)
            
            # Add all embeddings
            self.faiss_index.add(embeddings.astype(np.float32))
            
            # Save updated index
            await self._save_index()
            
            logger.info(f"Successfully rebuilt FAISS index with {len(valid_texts)} vectors")
            
        except Exception as e:
            logger.error("Failed to rebuild index", error=str(e))
            raise
    
    async def close(self):
        """Cleanup resources"""
        logger.info("Closing RAG pipeline...")
        # Nothing specific to cleanup for sentence-transformers and FAISS
        pass