"""
Model Evaluation Script for SeaSense
Evaluates RAG pipeline performance using various metrics
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime
import pandas as pd
import numpy as np
from dotenv import load_dotenv

# FIXED: Add project root to path (go up 2 levels from tests/evaluation/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from app.services.rag_pipeline import RAGPipeline
from app.services.llm_client import LLMClient
from sentence_transformers import SentenceTransformer, util

load_dotenv()


class ModelEvaluator:
    """Comprehensive model evaluation for SeaSense RAG pipeline"""
    
    def __init__(self):
        self.rag_pipeline = None
        self.llm_client = None
        self.results_dir = Path("./evaluation_results")
        self.results_dir.mkdir(exist_ok=True)
        
    async def initialize(self):
        """Initialize components"""
        print("Initializing evaluation components...")
        self.rag_pipeline = RAGPipeline()
        await self.rag_pipeline.initialize()
        self.llm_client = LLMClient()
        print("Initialization complete\n")
    
    def _normalize_float_id(self, float_id: str) -> str:
        """Normalize float ID for comparison: remove b' prefix, quotes, and profile suffix"""
        if not float_id:
            return ""
        
        # Remove b' prefix and trailing '
        if float_id.startswith("b'") and float_id.endswith("'"):
            float_id = float_id[2:-1]
        
        # Remove profile number suffix (e.g., _073, _011)
        if '_' in float_id:
            float_id = float_id.split('_')[0]
        
        # Remove whitespace
        float_id = float_id.strip()
        
        return float_id
    
    async def evaluate_retrieval_quality(self, test_cases: List[Dict]) -> Dict[str, float]:
        """
        Evaluate retrieval quality using test cases
        
        Metrics:
        - Precision@K: Relevant retrieved docs / Total retrieved docs
        - Recall@K: Relevant retrieved docs / Total relevant docs
        - MRR (Mean Reciprocal Rank): Average of 1/rank of first relevant result
        - NDCG (Normalized Discounted Cumulative Gain)
        """
        print("** EVALUATING RETRIEVAL QUALITY **")
        print("=" * 60)
        
        precision_scores = []
        recall_scores = []
        mrr_scores = []
        
        for i, test_case in enumerate(test_cases, 1):
            query = test_case["query"]
            expected_float_ids = set(test_case.get("relevant_float_ids", []))
            
            print(f"\n{i}. Query: {query[:80]}...")
            
            # Retrieve chunks
            retrieved_chunks = await self.rag_pipeline.retrieve_relevant_chunks(
                query, top_k=5
            )
            
            # Extract float IDs from retrieved chunks
            retrieved_float_ids = set()
            for chunk in retrieved_chunks:
                # Float ID is at root level, not in metadata
                float_id = chunk.get("float_id")
                if float_id:
                    # Normalize float ID: remove b' prefix and profile suffix for matching
                    normalized_id = self._normalize_float_id(float_id)
                    retrieved_float_ids.add(normalized_id)
            
            # Normalize expected float IDs too
            normalized_expected = set(self._normalize_float_id(fid) for fid in expected_float_ids)
            
            # Calculate metrics
            if normalized_expected:
                relevant_retrieved = normalized_expected.intersection(retrieved_float_ids)
                
                precision = len(relevant_retrieved) / len(retrieved_float_ids) if retrieved_float_ids else 0
                recall = len(relevant_retrieved) / len(normalized_expected) if normalized_expected else 0
                
                # MRR: Find rank of first relevant result
                rank = None
                for idx, chunk in enumerate(retrieved_chunks, 1):
                    fid = self._normalize_float_id(chunk.get("float_id", ""))
                    if fid in normalized_expected:
                        rank = idx
                        break
                mrr = 1.0 / rank if rank else 0.0
                
                precision_scores.append(precision)
                recall_scores.append(recall)
                mrr_scores.append(mrr)
                
                print(f"   Precision@5: {precision:.3f}")
                print(f"   Recall@5: {recall:.3f}")
                print(f"   MRR: {mrr:.3f}")
            else:
                print(f"   ⚠️ No expected float IDs provided for this test case")
        
        avg_metrics = {
            "precision_at_5": np.mean(precision_scores) if precision_scores else 0.0,
            "recall_at_5": np.mean(recall_scores) if recall_scores else 0.0,
            "mrr": np.mean(mrr_scores) if mrr_scores else 0.0,
        }
        
        # Calculate F1 score
        if avg_metrics["precision_at_5"] + avg_metrics["recall_at_5"] > 0:
            avg_metrics["f1_score"] = 2 * (avg_metrics["precision_at_5"] * avg_metrics["recall_at_5"]) / \
                                     (avg_metrics["precision_at_5"] + avg_metrics["recall_at_5"])
        else:
            avg_metrics["f1_score"] = 0.0
        
        print("\n" + "=" * 60)
        print("** RETRIEVAL METRICS SUMMARY **")
        print("=" * 60)
        for metric, value in avg_metrics.items():
            print(f"{metric.upper():.<40} {value:.4f}")
        
        return avg_metrics
    
    async def evaluate_generation_quality(self, test_cases: List[Dict]) -> Dict[str, Any]:
        """
        Evaluate generation quality
        
        Metrics:
        - Response relevance (semantic similarity)
        - Answer completeness
        - Factual consistency
        - Token efficiency
        """
        print("\n\n** EVALUATING GENERATION QUALITY **")
        print("=" * 60)
        
        relevance_scores = []
        token_counts = []
        response_times = []
        keyword_scores = []
        
        for i, test_case in enumerate(test_cases, 1):
            query = test_case["query"]
            expected_answer_keywords = test_case.get("expected_keywords", [])
            
            print(f"\n{i}. Query: {query[:80]}...")
            
            # Retrieve and generate
            start_time = asyncio.get_event_loop().time()
            retrieved_chunks = await self.rag_pipeline.retrieve_relevant_chunks(query, top_k=3)
            response = await self.llm_client.analyze_query_and_generate_response(
                query, retrieved_chunks
            )
            elapsed_time = asyncio.get_event_loop().time() - start_time
            
            answer = response.get("answer", "")
            tokens_used = response.get("tokens_used", 0)
            
            # FIXED: Proper check for empty answers (convert to string first)
            answer_str = str(answer) if answer is not None else ""
            if not answer_str.strip():
                print(f"   Warning: Empty or invalid answer, skipping similarity calculation")
                token_counts.append(tokens_used)
                response_times.append(elapsed_time)
                print(f"   Tokens Used: {tokens_used}")
                print(f"   Response Time: {elapsed_time:.2f}s")
                print(f"   Answer Preview: [Empty or invalid answer]")
                print()
                continue
            
            # Use answer_str for all subsequent operations
            answer = answer_str
            
            # Calculate semantic similarity with expected answer if provided
            if "expected_answer" in test_case:
                try:
                    embedding_model = self.rag_pipeline.embedding_model
                    answer_embedding = embedding_model.encode(str(answer))
                    expected_embedding = embedding_model.encode(str(test_case["expected_answer"]))
                    # FIXED: Handle batch embeddings by ensuring we get the first (and only) element
                    similarity_tensor = util.cos_sim(answer_embedding, expected_embedding)
                    if similarity_tensor.numel() > 1:
                        similarity = similarity_tensor[0, 0].item()
                    else:
                        similarity = similarity_tensor.item()
                    relevance_scores.append(similarity)
                    print(f"   Semantic Similarity: {similarity:.3f}")
                except Exception as e:
                    print(f"   Warning: Could not calculate similarity: {str(e)}")

            
            # Check keyword presence
            if expected_answer_keywords:
                keyword_matches = sum(1 for kw in expected_answer_keywords if kw.lower() in answer.lower())
                keyword_score = keyword_matches / len(expected_answer_keywords)
                keyword_scores.append(keyword_score)
                print(f"   Keyword Coverage: {keyword_score:.3f} ({keyword_matches}/{len(expected_answer_keywords)})")
            
            token_counts.append(tokens_used)
            response_times.append(elapsed_time)
            
            print(f"   Tokens Used: {tokens_used}")
            print(f"   Response Time: {elapsed_time:.2f}s")
            print(f"   Answer Preview: {answer[:100]}...")
        
        avg_metrics = {
            "avg_semantic_similarity": np.mean(relevance_scores) if relevance_scores else 0.0,
            "avg_keyword_coverage": np.mean(keyword_scores) if keyword_scores else 0.0,
            "avg_tokens_per_query": np.mean(token_counts) if token_counts else 0.0,
            "avg_response_time_seconds": np.mean(response_times) if response_times else 0.0,
            "total_queries": len(test_cases),
            "total_tokens_used": sum(token_counts)
        }
        
        print("\n" + "=" * 60)
        print("** GENERATION METRICS SUMMARY **")
        print("=" * 60)
        for metric, value in avg_metrics.items():
            print(f"{metric.upper():.<40} {value:.4f}")
        
        return avg_metrics
    
    async def evaluate_end_to_end(self, test_cases: List[Dict]) -> Dict[str, Any]:
        """Complete end-to-end evaluation"""
        print("\n" + "=" * 80)
        print("** STARTING COMPREHENSIVE MODEL EVALUATION **")
        print("=" * 80)
        print(f"Test Cases: {len(test_cases)}")
        print(f"Timestamp: {datetime.now().isoformat()}\n")
        
        # Run evaluations
        retrieval_metrics = await self.evaluate_retrieval_quality(test_cases)
        generation_metrics = await self.evaluate_generation_quality(test_cases)
        
        # Combine results
        all_metrics = {
            "timestamp": datetime.now().isoformat(),
            "model_config": {
                "llm_model": self.llm_client.model,
                "llm_temperature": self.llm_client.temperature,
                "llm_max_tokens": self.llm_client.max_tokens,
                "embedding_model": self.rag_pipeline.embedding_model_name,
                "max_retrieval_chunks": self.rag_pipeline.max_retrieval_chunks,
            },
            "retrieval_metrics": retrieval_metrics,
            "generation_metrics": generation_metrics,
        }
        
        # Save results
        output_file = self.results_dir / f"evaluation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w') as f:
            json.dump(all_metrics, f, indent=2)
        
        print(f"\n✅ Results saved to: {output_file}")
        
        return all_metrics
    
    def load_test_cases(self, test_file: str = "benchmark_queries.json") -> List[Dict]:
        """Load test cases from JSON file"""
        test_path = Path(__file__).parent / test_file
        
        if test_path.exists():
            with open(test_path, 'r') as f:
                data = json.load(f)
                return data.get("queries", [])
        else:
            print(f"⚠️ Test file not found: {test_path}")
            print("Using default test cases...")
            return self.get_default_test_cases()
    
    def get_default_test_cases(self) -> List[Dict]:
        """Get default test cases"""
        return [
            {
                "id": 1,
                "query": "What is the temperature profile at 100m depth?",
                "category": "statistical",
                "relevant_float_ids": [],
                "expected_keywords": ["temperature", "depth", "100m", "celsius"],
                "expected_answer": "The temperature at 100m depth varies across different float measurements."
            },
            {
                "id": 2,
                "query": "Show me salinity data from the Indian Ocean",
                "category": "geographical",
                "relevant_float_ids": [],
                "expected_keywords": ["salinity", "Indian Ocean", "PSU", "practical salinity"],
            },
            {
                "id": 3,
                "query": "What are the latest measurements from float R1902672?",
                "category": "specific_float",
                "relevant_float_ids": ["R1902672"],
                "expected_keywords": ["R1902672", "temperature", "salinity", "pressure"],
            },
            {
                "id": 4,
                "query": "Compare temperature trends between different ocean regions",
                "category": "comparative",
                "relevant_float_ids": [],
                "expected_keywords": ["temperature", "trend", "region", "comparison"],
            },
            {
                "id": 5,
                "query": "What is the pressure at maximum depth?",
                "category": "statistical",
                "relevant_float_ids": [],
                "expected_keywords": ["pressure", "depth", "maximum", "dbar"],
            },
        ]


async def main():
    """Run evaluation"""
    evaluator = ModelEvaluator()
    await evaluator.initialize()
    
    # Load test cases
    test_cases = evaluator.load_test_cases()
    
    # Run evaluation
    results = await evaluator.evaluate_end_to_end(test_cases)
    
    print("\n" + "=" * 80)
    print("** EVALUATION COMPLETE **")
    print("=" * 80)
    print(f"\nCheck the 'evaluation_results' folder for detailed metrics.")


if __name__ == "__main__":
    asyncio.run(main())
