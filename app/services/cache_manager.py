"""
Cache Manager for SeaSense
Handles caching of query results and data to improve performance
"""

import os
import json
import hashlib
from typing import Any, Optional, Dict, List
from datetime import datetime, timedelta
import structlog

logger = structlog.get_logger()


class CacheManager:
    """Manages caching for SeaSense queries and data"""
    
    def __init__(self):
        self.use_redis = os.getenv("USE_REDIS_CACHE", "False").lower() == "true"
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        
        # In-memory cache as fallback
        self.memory_cache = {}
        self.cache_timestamps = {}
        self.max_memory_items = 1000
        
        # Redis client (if available)
        self.redis_client = None
        
        # Default TTL settings
        self.default_ttl = 3600  # 1 hour
        self.query_ttl = 1800    # 30 minutes for query results
        self.data_ttl = 7200     # 2 hours for data chunks
        
        logger.info(f"Cache manager initialized with Redis: {self.use_redis}")
    
    async def initialize(self):
        """Initialize cache connections"""
        if self.use_redis:
            try:
                import redis.asyncio as redis
                self.redis_client = redis.from_url(self.redis_url)
                
                # Test connection
                await self.redis_client.ping()
                logger.info("Redis cache connected successfully")
                
            except ImportError:
                logger.warning("Redis not available, falling back to memory cache")
                self.use_redis = False
                
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                logger.info("Falling back to memory cache")
                self.use_redis = False
        
        logger.info("Cache manager initialized")
    
    async def get(self, key: str) -> Optional[Any]:
        """Retrieve value from cache"""
        try:
            if self.use_redis and self.redis_client:
                cached_data = await self.redis_client.get(key)
                if cached_data:
                    return json.loads(cached_data.decode('utf-8'))
            else:
                # Check memory cache
                if key in self.memory_cache:
                    # Check if expired
                    timestamp = self.cache_timestamps.get(key)
                    if timestamp and datetime.now() - timestamp < timedelta(seconds=self.default_ttl):
                        return self.memory_cache[key]
                    else:
                        # Remove expired item
                        del self.memory_cache[key]
                        if key in self.cache_timestamps:
                            del self.cache_timestamps[key]
            
            return None
            
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Store value in cache"""
        try:
            ttl = ttl or self.default_ttl
            
            if self.use_redis and self.redis_client:
                serialized_value = json.dumps(value, default=str)
                await self.redis_client.setex(key, ttl, serialized_value)
                return True
            else:
                # Use memory cache
                # Implement simple LRU by removing oldest items if at capacity
                if len(self.memory_cache) >= self.max_memory_items:
                    self._evict_oldest_memory_items(100)  # Remove 100 oldest items
                
                self.memory_cache[key] = value
                self.cache_timestamps[key] = datetime.now()
                return True
                
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete value from cache"""
        try:
            if self.use_redis and self.redis_client:
                result = await self.redis_client.delete(key)
                return result > 0
            else:
                if key in self.memory_cache:
                    del self.memory_cache[key]
                if key in self.cache_timestamps:
                    del self.cache_timestamps[key]
                return True
                
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        try:
            if self.use_redis and self.redis_client:
                return await self.redis_client.exists(key) > 0
            else:
                if key in self.memory_cache:
                    # Check if expired
                    timestamp = self.cache_timestamps.get(key)
                    if timestamp and datetime.now() - timestamp < timedelta(seconds=self.default_ttl):
                        return True
                    else:
                        # Remove expired item
                        if key in self.memory_cache:
                            del self.memory_cache[key]
                        if key in self.cache_timestamps:
                            del self.cache_timestamps[key]
                return False
                
        except Exception as e:
            logger.error(f"Cache exists error for key {key}: {e}")
            return False
    
    def _evict_oldest_memory_items(self, count: int):
        """Remove oldest items from memory cache"""
        if not self.cache_timestamps:
            return
            
        # Sort by timestamp and remove oldest
        sorted_keys = sorted(self.cache_timestamps.keys(), key=lambda k: self.cache_timestamps[k])
        
        for key in sorted_keys[:count]:
            if key in self.memory_cache:
                del self.memory_cache[key]
            if key in self.cache_timestamps:
                del self.cache_timestamps[key]
    
    def generate_cache_key(self, prefix: str, *args) -> str:
        """Generate a consistent cache key"""
        key_data = f"{prefix}:" + ":".join(str(arg) for arg in args)
        return hashlib.md5(key_data.encode()).hexdigest()
    
    async def cache_query_result(
        self, 
        query: str, 
        result: Dict[str, Any], 
        filters: Optional[Dict[str, Any]] = None
    ) -> str:
        """Cache a query result with appropriate key"""
        cache_key = self.generate_cache_key("query", query, str(filters or {}))
        
        # Add caching metadata
        cached_result = {
            **result,
            "cached_at": datetime.now().isoformat(),
            "cache_key": cache_key
        }
        
        success = await self.set(cache_key, cached_result, ttl=self.query_ttl)
        
        if success:
            logger.debug(f"Cached query result with key: {cache_key}")
        
        return cache_key
    
    async def get_cached_query_result(
        self, 
        query: str, 
        filters: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """Retrieve cached query result"""
        cache_key = self.generate_cache_key("query", query, str(filters or {}))
        
        result = await self.get(cache_key)
        
        if result:
            logger.debug(f"Retrieved cached query result for key: {cache_key}")
        
        return result
    
    async def cache_data_chunks(self, chunks: List[Dict[str, Any]], identifier: str) -> str:
        """Cache processed data chunks"""
        cache_key = self.generate_cache_key("data_chunks", identifier)
        
        cached_data = {
            "chunks": chunks,
            "cached_at": datetime.now().isoformat(),
            "count": len(chunks)
        }
        
        success = await self.set(cache_key, cached_data, ttl=self.data_ttl)
        
        if success:
            logger.debug(f"Cached {len(chunks)} data chunks with key: {cache_key}")
        
        return cache_key
    
    async def get_cached_data_chunks(self, identifier: str) -> Optional[List[Dict[str, Any]]]:
        """Retrieve cached data chunks"""
        cache_key = self.generate_cache_key("data_chunks", identifier)
        
        result = await self.get(cache_key)
        
        if result and "chunks" in result:
            logger.debug(f"Retrieved {len(result['chunks'])} cached data chunks")
            return result["chunks"]
        
        return None
    
    async def cache_visualization(self, viz_params: Dict[str, Any], plot_url: str) -> str:
        """Cache visualization parameters and result"""
        cache_key = self.generate_cache_key("visualization", str(viz_params))
        
        cached_viz = {
            "parameters": viz_params,
            "plot_url": plot_url,
            "cached_at": datetime.now().isoformat()
        }
        
        success = await self.set(cache_key, cached_viz, ttl=7200)  # 2 hours for visualizations
        
        if success:
            logger.debug(f"Cached visualization with key: {cache_key}")
        
        return cache_key
    
    async def get_cached_visualization(self, viz_params: Dict[str, Any]) -> Optional[str]:
        """Retrieve cached visualization URL"""
        cache_key = self.generate_cache_key("visualization", str(viz_params))
        
        result = await self.get(cache_key)
        
        if result and "plot_url" in result:
            logger.debug(f"Retrieved cached visualization: {result['plot_url']}")
            return result["plot_url"]
        
        return None
    
    async def clear_expired_items(self):
        """Clear expired items from memory cache"""
        if not self.use_redis:
            expired_keys = []
            current_time = datetime.now()
            
            for key, timestamp in self.cache_timestamps.items():
                if current_time - timestamp > timedelta(seconds=self.default_ttl):
                    expired_keys.append(key)
            
            for key in expired_keys:
                if key in self.memory_cache:
                    del self.memory_cache[key]
                if key in self.cache_timestamps:
                    del self.cache_timestamps[key]
            
            if expired_keys:
                logger.debug(f"Cleared {len(expired_keys)} expired cache items")
    
    async def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        if self.use_redis and self.redis_client:
            try:
                info = await self.redis_client.info()
                return {
                    "type": "redis",
                    "connected": True,
                    "memory_usage": info.get("used_memory_human", "unknown"),
                    "total_keys": info.get("db0", {}).get("keys", 0) if "db0" in info else 0,
                    "redis_version": info.get("redis_version", "unknown")
                }
            except Exception as e:
                return {
                    "type": "redis",
                    "connected": False,
                    "error": str(e)
                }
        else:
            return {
                "type": "memory", 
                "total_items": len(self.memory_cache),
                "max_items": self.max_memory_items,
                "memory_usage_estimate": f"{len(str(self.memory_cache)) / 1024:.1f}KB"
            }
    
    async def flush_all(self) -> bool:
        """Clear all cached data"""
        try:
            if self.use_redis and self.redis_client:
                await self.redis_client.flushdb()
            else:
                self.memory_cache.clear()
                self.cache_timestamps.clear()
            
            logger.info("Cache flushed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to flush cache: {e}")
            return False
    
    async def close(self):
        """Close cache connections"""
        if self.redis_client:
            try:
                await self.redis_client.close()
                logger.info("Redis connection closed")
            except Exception as e:
                logger.error(f"Error closing Redis connection: {e}")
        
        # Clear memory cache
        self.memory_cache.clear()
        self.cache_timestamps.clear()


# Utility functions for common cache operations
def create_query_cache_key(query: str, filters: Optional[Dict] = None) -> str:
    """Create a standardized cache key for queries"""
    filter_str = json.dumps(filters, sort_keys=True) if filters else ""
    key_string = f"query:{query}:{filter_str}"
    return hashlib.md5(key_string.encode()).hexdigest()


def create_data_cache_key(float_id: str, date_range: str) -> str:
    """Create a standardized cache key for data"""
    key_string = f"data:{float_id}:{date_range}"
    return hashlib.md5(key_string.encode()).hexdigest()


class CacheDecorator:
    """Decorator for caching function results"""
    
    def __init__(self, cache_manager: CacheManager, ttl: int = 3600):
        self.cache_manager = cache_manager
        self.ttl = ttl
    
    def __call__(self, func):
        async def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            cache_key = self.cache_manager.generate_cache_key(
                func.__name__, 
                *args, 
                **kwargs
            )
            
            # Try to get from cache
            cached_result = await self.cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            await self.cache_manager.set(cache_key, result, ttl=self.ttl)
            
            return result
        
        return wrapper