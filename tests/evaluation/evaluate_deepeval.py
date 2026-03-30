"""
DeepEval-based Model Evaluation for SeaSense
Advanced LLM evaluation using DeepEval metrics
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
from dotenv import load_dotenv

# FIXED: Add project root to path (go up 2 levels from tests/evaluation/)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from app.services.rag_pipeline import RAGPipeline
from app.services.llm_client import LLMClient

# DeepEval imports
try:
    from deepeval import evaluate
    from deepeval.metrics import (
        AnswerRelevancyMetric,
        FaithfulnessMetric,
        ContextualRelevancyMetric,
        HallucinationMetric,
        BiasMetric,
        ToxicityMetric,
    )
    from deepeval.test_case import LLMTestCase
    DEEPEVAL_AVAILABLE = True
except ImportError:
    DEEPEVAL_AVAILABLE = False
    # Create a dummy class to prevent NameError
    LLMTestCase = None
    print("⚠️  DeepEval not installed. Install with: pip install deepeval")

load_dotenv()


class DeepEvalEvaluator:
    """DeepEval-based evaluation for SeaSense RAG pipeline"""
    
    def __init__(self):
        self.rag_pipeline = None
        self.llm_client = None
        self.results_dir = Path("./evaluation_results")
        self.results_dir.mkdir(exist_ok=True)
        
        if not DEEPEVAL_AVAILABLE:
            raise ImportError("DeepEval is not installed. Run: pip install deepeval")
        
    async def initialize(self):
        """Initialize components"""
        print("🚀 Initializing DeepEval evaluation components...")
        self.rag_pipeline = RAGPipeline()
        await self.rag_pipeline.initialize()
        self.llm_client = LLMClient()
        print("✅ Initialization complete\n")
    
    async def prepare_test_cases(self, queries: List[Dict]) -> List[LLMTestCase]:
        """
        Prepare DeepEval test cases by running queries through the RAG pipeline
        """
        print("📝 Preparing DeepEval test cases...")
        print("=" * 60)
        
        test_cases = []
        
        for i, query_data in enumerate(queries, 1):
            query = query_data["query"]
            print(f"\n{i}. Processing: {query[:80]}...")
            
            try:
                # Retrieve relevant chunks
                retrieved_chunks = await self.rag_pipeline.retrieve_relevant_chunks(
                    query, top_k=3
                )
                
                # Generate response
                response = await self.llm_client.analyze_query_and_generate_response(
                    query, retrieved_chunks
                )
                
                actual_output = response.get("answer", "")
                
                # Prepare context from retrieved chunks
                retrieval_context = [chunk.get("text", "") for chunk in retrieved_chunks]
                
                # Create DeepEval test case
                test_case = LLMTestCase(
                    input=query,
                    actual_output=actual_output,
                    expected_output=query_data.get("expected_answer"),
                    retrieval_context=retrieval_context,
                    context=retrieval_context,  # Some metrics use 'context' instead
                )
                
                test_cases.append(test_case)
                print(f"   ✅ Test case created")
                
            except Exception as e:
                print(f"   ❌ Error creating test case: {e}")
                continue
        
        print(f"\n✅ Prepared {len(test_cases)} test cases")
        return test_cases
    
    def create_metrics(self) -> List[Any]:
        """
        Create DeepEval metrics for evaluation
        
        Available metrics:
        - AnswerRelevancyMetric: Measures how relevant the answer is to the query
        - FaithfulnessMetric: Measures if the answer is faithful to the context
        - ContextualRelevancyMetric: Measures relevance of retrieved context
        - HallucinationMetric: Detects hallucinations in the response
        - BiasMetric: Detects bias in the response
        - ToxicityMetric: Detects toxic content
        """
        print("\n📊 Creating DeepEval metrics...")
        
        metrics = [
            AnswerRelevancyMetric(
                threshold=0.7,
                model="gpt-4o-mini",
                include_reason=True
            ),
            FaithfulnessMetric(
                threshold=0.7,
                model="gpt-4o-mini",
                include_reason=True
            ),
            ContextualRelevancyMetric(
                threshold=0.7,
                model="gpt-4o-mini",
                include_reason=True
            ),
            HallucinationMetric(
                threshold=0.5,
                model="gpt-4o-mini",
                include_reason=True
            ),
        ]
        
        # Optional metrics (may require additional configuration)
        try:
            metrics.append(BiasMetric(
                threshold=0.5,
                model="gpt-4o-mini",
                include_reason=True
            ))
        except Exception as e:
            print(f"   ⚠️  BiasMetric not available: {e}")
        
        try:
            metrics.append(ToxicityMetric(
                threshold=0.5,
                model="gpt-4o-mini",
                include_reason=True
            ))
        except Exception as e:
            print(f"   ⚠️  ToxicityMetric not available: {e}")
        
        print(f"✅ Created {len(metrics)} metrics")
        for metric in metrics:
            print(f"   - {metric.__class__.__name__}")
        
        return metrics
    
    async def run_evaluation(self, test_cases: List[LLMTestCase], metrics: List[Any], verbose: bool = False) -> Dict[str, Any]:
        """
        Run DeepEval evaluation
        
        Args:
            test_cases: List of test cases to evaluate
            metrics: List of metrics to use
            verbose: If True, show detailed progress for each test case
        """
        print("\n" + "=" * 80)
        print("🎯 RUNNING DEEPEVAL EVALUATION")
        print("=" * 80)
        print(f"Evaluating {len(test_cases)} test cases with {len(metrics)} metrics...")
        
        results = {
            "timestamp": datetime.now().isoformat(),
            "model_config": {
                "llm_model": self.llm_client.model,
                "llm_temperature": self.llm_client.temperature,
                "llm_max_tokens": self.llm_client.max_tokens,
                "embedding_model": self.rag_pipeline.embedding_model_name,
            },
            "total_test_cases": len(test_cases),
            "metrics_evaluated": [m.__class__.__name__ for m in metrics],
            "detailed_results": []
        }
        
        # Evaluate each test case with each metric
        for i, test_case in enumerate(test_cases, 1):
            if verbose:
                print(f"\n📝 Evaluating Test Case {i}/{len(test_cases)}")
                print(f"Query: {test_case.input[:80]}...")
            else:
                print(f"📝 Test Case {i}/{len(test_cases)}...", end=" ", flush=True)
            
            case_results = {
                "query": test_case.input,
                "actual_output": test_case.actual_output,
                "expected_output": test_case.expected_output,
                "metric_scores": {}
            }
            
            for metric in metrics:
                try:
                    metric_name = metric.__class__.__name__
                    if verbose:
                        print(f"   • Evaluating {metric_name}...", end=" ", flush=True)
                    
                    # Use async measure if available, otherwise use sync
                    if hasattr(metric, 'a_measure'):
                        await metric.a_measure(test_case)
                    else:
                        metric.measure(test_case)
                    
                    score = metric.score
                    passed = metric.is_successful()
                    reason = getattr(metric, 'reason', None)
                    
                    case_results["metric_scores"][metric_name] = {
                        "score": score,
                        "passed": passed,
                        "threshold": metric.threshold,
                        "reason": reason
                    }
                    
                    if verbose:
                        status = "✅ PASS" if passed else "❌ FAIL"
                        print(f"{status} (Score: {score:.3f})")
                    
                except Exception as e:
                    if verbose:
                        print(f"❌ ERROR: {e}")
                    else:
                        print(f"⚠️ {metric_name[:15]} error", end=" ")
                    case_results["metric_scores"][metric_name] = {
                        "error": str(e),
                        "passed": False,
                        "score": 0.0
                    }
            
            if not verbose:
                print("✅")
            
            results["detailed_results"].append(case_results)
        
        # Calculate aggregate metrics
        print("\n" + "=" * 80)
        print("📈 AGGREGATE METRICS")
        print("=" * 80)
        
        aggregate = {}
        for metric in metrics:
            metric_name = metric.__class__.__name__
            scores = []
            pass_count = 0
            
            for case_result in results["detailed_results"]:
                metric_result = case_result["metric_scores"].get(metric_name, {})
                if "score" in metric_result:
                    scores.append(metric_result["score"])
                    if metric_result["passed"]:
                        pass_count += 1
            
            if scores:
                avg_score = sum(scores) / len(scores)
                pass_rate = (pass_count / len(scores)) * 100
                
                aggregate[metric_name] = {
                    "average_score": avg_score,
                    "pass_rate": pass_rate,
                    "total_cases": len(scores),
                    "passed_cases": pass_count,
                    "failed_cases": len(scores) - pass_count
                }
                
                print(f"\n{metric_name}:")
                print(f"  Average Score:    {avg_score:.4f}")
                print(f"  Pass Rate:        {pass_rate:.2f}%")
                print(f"  Passed:           {pass_count}/{len(scores)}")
        
        results["aggregate_metrics"] = aggregate
        
        return results
    
    def save_results(self, results: Dict[str, Any]) -> Path:
        """Save evaluation results to JSON file"""
        output_file = self.results_dir / f"deepeval_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Results saved to: {output_file}")
        return output_file
    
    def print_summary(self, results: Dict[str, Any]):
        """Print comprehensive evaluation summary"""
        print("\n" + "=" * 80)
        print("🎉 DEEPEVAL EVALUATION COMPLETE")
        print("=" * 80)
        
        aggregate = results.get("aggregate_metrics", {})
        
        print(f"\n📊 Summary:")
        print(f"   Total Test Cases: {results['total_test_cases']}")
        print(f"   Metrics Evaluated: {len(results['metrics_evaluated'])}")
        
        if aggregate:
            print(f"\n🏆 Overall Performance:")
            total_scores = [m["average_score"] for m in aggregate.values()]
            overall_avg = sum(total_scores) / len(total_scores) if total_scores else 0
            print(f"   Overall Average Score: {overall_avg:.4f}")
            
            total_pass_rates = [m["pass_rate"] for m in aggregate.values()]
            overall_pass_rate = sum(total_pass_rates) / len(total_pass_rates) if total_pass_rates else 0
            print(f"   Overall Pass Rate: {overall_pass_rate:.2f}%")
            
            # Print detailed breakdown by metric
            print(f"\n📋 Detailed Metrics Breakdown:")
            print(f"{'Metric':<30} {'Avg Score':<12} {'Pass Rate':<12} {'Passed/Total'}")
            print("-" * 80)
            for metric_name, metric_data in aggregate.items():
                avg_score = metric_data['average_score']
                pass_rate = metric_data['pass_rate']
                passed = metric_data['passed_cases']
                total = metric_data['total_cases']
                
                # Color-code based on pass rate
                if pass_rate >= 80:
                    status = "✅"
                elif pass_rate >= 60:
                    status = "⚠️ "
                else:
                    status = "❌"
                
                print(f"{status} {metric_name:<27} {avg_score:>6.4f}      {pass_rate:>6.2f}%      {passed}/{total}")
            
            # Print test case summary
            print(f"\n📝 Test Case Summary:")
            for i, case_result in enumerate(results['detailed_results'], 1):
                query = case_result['query'][:60] + "..." if len(case_result['query']) > 60 else case_result['query']
                
                # Count passes
                total_metrics = len(case_result['metric_scores'])
                passed_metrics = sum(1 for m in case_result['metric_scores'].values() 
                                   if 'passed' in m and m['passed'])
                
                status = "✅" if passed_metrics == total_metrics else "⚠️ " if passed_metrics >= total_metrics * 0.5 else "❌"
                print(f"{status} TC{i}: {query} ({passed_metrics}/{total_metrics} metrics passed)")
    
    def load_test_queries(self, test_file: str = "benchmark_queries.json") -> List[Dict]:
        """Load test queries from JSON file"""
        test_path = Path(__file__).parent / test_file
        
        if test_path.exists():
            with open(test_path, 'r') as f:
                data = json.load(f)
                return data.get("queries", [])
        else:
            print(f"⚠️  Test file not found: {test_path}")
            print("Using default test queries...")
            return self.get_default_queries()
    
    def get_default_queries(self) -> List[Dict]:
        """Get default test queries"""
        return [
            {
                "id": 1,
                "query": "What is the temperature profile at 100m depth?",
                "expected_answer": "The temperature at 100m depth varies across different float measurements, typically ranging based on ocean region and season."
            },
            {
                "id": 2,
                "query": "Show me salinity data from the Indian Ocean",
                "expected_answer": "Salinity measurements from the Indian Ocean are available from multiple Argo floats, showing typical oceanic salinity values."
            },
            {
                "id": 3,
                "query": "What are the latest measurements from float R1902672?",
                "expected_answer": "Float R1902672 has recorded temperature, salinity, and pressure measurements at various depths during its deployment."
            },
        ]


async def main():
    """Run DeepEval evaluation"""
    
    if not DEEPEVAL_AVAILABLE:
        print("❌ DeepEval is not installed!")
        print("\nInstall with:")
        print("   pip install deepeval")
        print("\nOr add to requirements.txt:")
        print("   deepeval>=0.21.0")
        return
    
    print("=" * 80)
    print("🔬 SeaSense DeepEval Evaluation")
    print("=" * 80)
    print(f"Timestamp: {datetime.now().isoformat()}\n")
    
    # Option to run in verbose mode
    import argparse
    parser = argparse.ArgumentParser(description='Run DeepEval evaluation')
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='Show detailed progress for each test case')
    parser.add_argument('--limit', '-l', type=int, default=None,
                       help='Limit number of test cases to evaluate')
    args, _ = parser.parse_known_args()
    
    evaluator = DeepEvalEvaluator()
    await evaluator.initialize()
    
    # Load test queries
    queries = evaluator.load_test_queries()
    
    # Limit test cases if specified
    if args.limit and args.limit > 0:
        queries = queries[:args.limit]
        print(f"⚠️  Limiting evaluation to {args.limit} test cases\n")
    
    # Prepare test cases
    test_cases = await evaluator.prepare_test_cases(queries)
    
    if not test_cases:
        print("❌ No test cases prepared. Exiting.")
        return
    
    # Create metrics
    metrics = evaluator.create_metrics()
    
    # Run evaluation
    results = await evaluator.run_evaluation(test_cases, metrics, verbose=args.verbose)
    
    # Save results
    evaluator.save_results(results)
    
    # Print summary
    evaluator.print_summary(results)
    
    print("\n✨ Evaluation complete! Check the evaluation_results folder for details.")


if __name__ == "__main__":
    asyncio.run(main())
