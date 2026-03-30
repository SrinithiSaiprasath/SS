"""
Benchmark Retrieval Performance
Tests the speed of FAISS PQ retrieval with different query types
"""

import asyncio
import time
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.rag_pipeline import RAGPipeline
import numpy as np


async def benchmark_retrieval():
    """Benchmark retrieval performance"""
    
    print("🚀 Benchmarking RAG Pipeline Retrieval Performance")
    print("=" * 60)
    
    # Initialize RAG pipeline
    print("\n📦 Initializing RAG pipeline...")
    rag = RAGPipeline()
    await rag.initialize()
    
    # Get database stats
    stats = await rag.get_database_stats()
    print(f"✅ Loaded index with {stats['total_chunks']} chunks")
    print(f"   Embedding dimension: {stats['embedding_dimension']}")
    print(f"   Embedding model: {stats['embedding_model']}")
    print(f"   Index type: {'PQ (Product Quantization)' if rag.use_pq_index else 'Flat IP'}")
    
    if rag.use_pq_index:
        print(f"   PQ settings: {rag.pq_subquantizers} subquantizers, {rag.pq_nbits} bits")
    
    print("\n" + "=" * 60)
    
    # Test queries
    test_queries = [
        "What is the temperature at 1000m depth?",
        "Show salinity data from Atlantic Ocean",
        "Where are the Argo floats located?",
        "Temperature profiles by depth",
        "Ocean pressure measurements",
        "Dissolved oxygen levels",
        "Salinity and temperature correlation",
        "Float trajectory data",
        "Deep ocean temperature trends",
        "Surface temperature variations"
    ]
    
    print(f"\n🔍 Testing {len(test_queries)} queries (top_k=16)...\n")
    
    # Warm-up query (not counted)
    print("🔥 Warming up...")
    await rag.retrieve_relevant_chunks(test_queries[0], top_k=16)
    print("✅ Warm-up complete\n")
    
    # Benchmark
    times = []
    results_counts = []
    
    for i, query in enumerate(test_queries, 1):
        # Time the retrieval
        start = time.perf_counter()
        results = await rag.retrieve_relevant_chunks(query, top_k=16)
        elapsed = (time.perf_counter() - start) * 1000  # Convert to ms
        
        times.append(elapsed)
        results_counts.append(len(results))
        
        # Print result
        status = "✅" if len(results) > 0 else "⚠️"
        print(f"{status} Query {i:2d}: {elapsed:6.2f}ms | {len(results):2d} chunks | {query[:50]}")
    
    # Statistics
    print("\n" + "=" * 60)
    print("📊 Performance Statistics")
    print("=" * 60)
    
    times_array = np.array(times)
    
    print(f"\nRetrieval Time (milliseconds):")
    print(f"  Average:     {np.mean(times_array):6.2f} ms")
    print(f"  Median:      {np.median(times_array):6.2f} ms")
    print(f"  Min:         {np.min(times_array):6.2f} ms")
    print(f"  Max:         {np.max(times_array):6.2f} ms")
    print(f"  Std Dev:     {np.std(times_array):6.2f} ms")
    
    print(f"\nRetrieval Results:")
    print(f"  Avg chunks:  {np.mean(results_counts):.1f}")
    print(f"  Total queries: {len(test_queries)}")
    print(f"  Success rate:  {sum(1 for c in results_counts if c > 0) / len(results_counts) * 100:.1f}%")
    
    # Performance rating
    avg_time = np.mean(times_array)
    if avg_time < 20:
        rating = "🚀 EXCELLENT (< 20ms)"
    elif avg_time < 50:
        rating = "✅ GOOD (< 50ms)"
    elif avg_time < 100:
        rating = "⚠️  FAIR (< 100ms)"
    else:
        rating = "❌ SLOW (> 100ms)"
    
    print(f"\n🎯 Performance Rating: {rating}")
    
    # Cache statistics
    if rag.enable_cache:
        print(f"\n💾 Cache Statistics:")
        print(f"  Cache enabled: Yes")
        print(f"  Cache entries: {len(rag._query_cache)}")
        print(f"  Cache TTL: {rag.cache_ttl}s")
        
        # Test cache hit
        print("\n🔄 Testing cache performance...")
        cache_query = test_queries[0]
        
        # First call (cache miss)
        start = time.perf_counter()
        await rag.retrieve_relevant_chunks(cache_query, top_k=16)
        miss_time = (time.perf_counter() - start) * 1000
        
        # Second call (cache hit)
        start = time.perf_counter()
        await rag.retrieve_relevant_chunks(cache_query, top_k=16)
        hit_time = (time.perf_counter() - start) * 1000
        
        speedup = miss_time / hit_time if hit_time > 0 else 0
        print(f"  Cache miss:  {miss_time:.2f} ms")
        print(f"  Cache hit:   {hit_time:.2f} ms")
        print(f"  Speedup:     {speedup:.1f}x faster")
    
    print("\n" + "=" * 60)
    print("✅ Benchmark complete!")
    print("=" * 60)


async def benchmark_embedding_speed():
    """Benchmark embedding generation speed"""
    
    print("\n\n🔬 Benchmarking Embedding Generation")
    print("=" * 60)
    
    rag = RAGPipeline()
    await rag.initialize()
    
    # Test texts of varying lengths
    test_texts = [
        "Temperature",
        "What is the ocean temperature?",
        "Show me temperature and salinity data from the Atlantic Ocean at 1000 meters depth",
        " ".join(["This is a longer text to test embedding performance."] * 10)
    ]
    
    print("\nGenerating embeddings for texts of different lengths...\n")
    
    for i, text in enumerate(test_texts, 1):
        start = time.perf_counter()
        embedding = rag.embedding_model.encode([text])
        elapsed = (time.perf_counter() - start) * 1000
        
        print(f"Text {i}: {len(text):4d} chars | {elapsed:6.2f} ms | {embedding.shape}")
    
    # Batch embedding test
    print("\n📦 Batch embedding test (100 queries)...")
    batch_texts = test_texts * 25  # 100 texts
    
    start = time.perf_counter()
    embeddings = rag.embedding_model.encode(batch_texts)
    elapsed = (time.perf_counter() - start) * 1000
    
    per_text = elapsed / len(batch_texts)
    throughput = len(batch_texts) / (elapsed / 1000)
    
    print(f"  Total time:   {elapsed:.2f} ms")
    print(f"  Per text:     {per_text:.2f} ms")
    print(f"  Throughput:   {throughput:.1f} texts/sec")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    try:
        # Run benchmarks
        asyncio.run(benchmark_retrieval())
        asyncio.run(benchmark_embedding_speed())
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Benchmark interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Benchmark failed: {e}")
        import traceback
        traceback.print_exc()
