"""
Rebuild FAISS Index with Product Quantization
Rebuilds the entire FAISS index with PQ optimization for faster retrieval
"""

import asyncio
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.rag_pipeline import RAGPipeline


async def rebuild_index_with_pq():
    """Rebuild FAISS index with Product Quantization"""
    
    print("🔧 Rebuilding FAISS Index with Product Quantization")
    print("=" * 60)
    
    # Initialize RAG pipeline
    print("\n📦 Initializing RAG pipeline...")
    rag = RAGPipeline()
    await rag.initialize()
    
    # Get current stats
    stats = await rag.get_database_stats()
    
    if stats['total_chunks'] == 0:
        print("❌ No chunks found in database!")
        print("   Please run data ingestion first:")
        print("   python scripts/ingest_data.py")
        return
    
    print(f"✅ Current index:")
    print(f"   Total chunks: {stats['total_chunks']}")
    print(f"   Embedding dimension: {stats['embedding_dimension']}")
    print(f"   Embedding model: {stats['embedding_model']}")
    
    # Show PQ settings
    print(f"\n🚀 PQ Settings:")
    print(f"   Use PQ: {rag.use_pq_index}")
    print(f"   Subquantizers: {rag.pq_subquantizers}")
    print(f"   Bits: {rag.pq_nbits}")
    
    if not rag.use_pq_index:
        print("\n⚠️  PQ is disabled in configuration!")
        print("   Set USE_PQ_INDEX=True in .env file")
        return
    
    # Confirm rebuild
    print("\n" + "=" * 60)
    print("⚠️  This will rebuild the entire FAISS index")
    print("   All existing index data will be replaced")
    print("=" * 60)
    
    response = input("\nProceed with rebuild? (yes/no): ").strip().lower()
    
    if response != 'yes':
        print("❌ Rebuild cancelled")
        return
    
    # Rebuild
    print("\n🔄 Rebuilding index with PQ optimization...")
    print("   This may take a few minutes depending on data size...\n")
    
    try:
        await rag.rebuild_index()
        
        # Get new stats
        new_stats = await rag.get_database_stats()
        
        print("\n✅ Index rebuilt successfully!")
        print(f"   Total chunks: {new_stats['total_chunks']}")
        print(f"   Index type: PQ (Product Quantization)")
        print(f"   Expected speedup: 4-8x faster retrieval")
        print(f"   Memory savings: ~75% reduction")
        
        print("\n💡 Next steps:")
        print("   1. Test retrieval speed: python scripts/benchmark_retrieval.py")
        print("   2. Export for offline: python scripts/export_embeddings.py")
        print("   3. Start the application: uvicorn app.main:app --reload")
        
    except Exception as e:
        print(f"\n❌ Rebuild failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    try:
        asyncio.run(rebuild_index_with_pq())
    except KeyboardInterrupt:
        print("\n\n⚠️  Rebuild interrupted by user")
