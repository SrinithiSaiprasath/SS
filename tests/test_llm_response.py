import asyncio
import sys
from pathlib import Path

# FIXED: Add project root to path (go up 1 level from tests/)
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.rag_pipeline import RAGPipeline
from app.services.llm_client import LLMClient


async def test():
    rag = RAGPipeline()
    await rag.initialize()
    
    llm = LLMClient()
    
    chunks = await rag.retrieve_relevant_chunks('What is the temperature at 100m depth?', top_k=3)
    print(f"Retrieved {len(chunks)} chunks")
    
    response = await llm.analyze_query_and_generate_response('What is the temperature at 100m depth?', chunks)
    
    print(f"\nResponse keys: {list(response.keys())}")
    print(f"Answer type: {type(response.get('answer'))}")
    print(f"Answer exists: {bool(response.get('answer'))}")
    if response.get('answer'):
        print(f"Answer length: {len(response.get('answer'))}")
        print(f"Answer preview: {response.get('answer')[:200]}")
    else:
        print("Answer is empty or None")


if __name__ == "__main__":
    asyncio.run(test())
