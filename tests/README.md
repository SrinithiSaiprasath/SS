# SeaSense Model Evaluation Tests

This directory contains evaluation and testing utilities for the SeaSense RAG pipeline.

## Files

- **`evaluate_model.py`**: Custom evaluation script with retrieval and generation metrics
- **`evaluate_deepeval.py`**: Advanced evaluation using DeepEval framework
- **`benchmark_queries.json`**: Standard test queries with expected results
- **`requirements_deepeval.txt`**: Additional dependencies for DeepEval
- **`__init__.py`**: Package initialization

## Quick Start

### 1. Install Dependencies

For standard evaluation:
```bash
cd FloatChat/floatchat
# Already installed with main requirements
```

For DeepEval evaluation:
```bash
pip install -r tests/requirements_deepeval.txt
```

### 2. Run Model Evaluation

**Standard Evaluation (Custom Metrics):**
```bash
cd FloatChat/floatchat
python tests/evaluate_model.py
```

**DeepEval Evaluation (Advanced LLM Metrics):**
```bash
cd FloatChat/floatchat
python tests/evaluate_deepeval.py
```

### 2. View Results

Results are saved in `evaluation_results/` directory with timestamp:
```
evaluation_results/
  ├── evaluation_20260131_143022.json
  ├── evaluation_20260131_150145.json
  └── ...
```

## Metrics Evaluated

### Standard Evaluation Metrics (`evaluate_model.py`)

**Retrieval Metrics:**
- **Precision@K**: Proportion of retrieved documents that are relevant
- **Recall@K**: Proportion of relevant documents that were retrieved
- **MRR (Mean Reciprocal Rank)**: Quality of ranking
- **F1-Score**: Harmonic mean of precision and recall

**Generation Metrics:**
- **Semantic Similarity**: Cosine similarity between generated and expected answers
- **Keyword Coverage**: Percentage of expected keywords present
- **Token Efficiency**: Average tokens used per query
- **Response Time**: Average time to generate response

### DeepEval Metrics (`evaluate_deepeval.py`)

**Answer Quality:**
- **Answer Relevancy**: Measures how relevant the answer is to the query
- **Faithfulness**: Measures if the answer is faithful to the retrieved context
- **Hallucination Detection**: Detects if the model generates information not in context

**Context Quality:**
- **Contextual Relevancy**: Measures relevance of retrieved context to the query

**Safety & Ethics:**
- **Bias Detection**: Detects potential bias in responses
- **Toxicity Detection**: Identifies toxic or harmful content

All DeepEval metrics include:
- Score (0.0 to 1.0)
- Pass/Fail based on threshold
- Detailed reasoning for the score

## Customizing Test Cases

Edit `benchmark_queries.json` to add your own test queries:

```json
{
  "id": 11,
  "query": "Your custom query here",
  "category": "statistical",
  "difficulty": "medium",
  "relevant_float_ids": ["R1902672", "R1902734"],
  "expected_keywords": ["keyword1", "keyword2"],
  "expected_answer": "Expected answer text here"
}
```

### Categories
- `statistical`: Queries requiring aggregation/statistics
- `geographical`: Location-based queries
- `specific_float`: Queries about specific float IDs
- `comparative`: Comparison queries
- `temporal`: Time-based queries
- `scientific`: Scientific pattern queries
- `metadata`: Database metadata queries

### Difficulty Levels
- `easy`: Single-hop retrieval, straightforward questions
- `medium`: Multi-hop retrieval or requires reasoning
- `hard`: Complex queries requiring multiple steps

## Model Configuration

The evaluator reads model settings from `.env`:

```bash
# LLM Configuration
LLM_MODEL=gpt-4o-mini
LLM_TEMPERATURE=0.3
LLM_MAX_TOKENS=2000

# Embedding Configuration
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
### Standard Evaluation Output

```
🚀 STARTING COMPREHENSIVE MODEL EVALUATION
================================================================================
Test Cases: 10
Timestamp: 2026-01-31T14:30:22.123456

📊 EVALUATING RETRIEVAL QUALITY
================================================================

1. Query: What is the temperature profile at 100m depth?...
   Precision@5: 0.800
   Recall@5: 0.667
   MRR: 1.000

📈 RETRIEVAL METRICS SUMMARY
PRECISION_AT_5................................. 0.7500
RECALL_AT_5.................................... 0.6800
MRR............................................ 0.8500
F1_SCORE....................................... 0.7140

🎉 EVALUATION COMPLETE
```

### DeepEval Evaluation Output

```
🔬 SeaSense DeepEval Evaluation
================================================================================

📝 Evaluating Test Case 1/3
Query: What is the temperature profile at 100m depth?...
   • Evaluating AnswerRelevancyMetric... ✅ PASS (Score: 0.856)
   • Evaluating FaithfulnessMetric... ✅ PASS (Score: 0.923)
   • Evaluating ContextualRelevancyMetric... ✅ PASS (Score: 0.789)
   • Evaluating HallucinationMetric... ✅ PASS (Score: 0.912)

📈 AGGREGATE METRICS
================================================================================

AnswerRelevancyMetric:
  Average Score:    0.8245
  Pass Rate:        100.00%
  Passed:           3/3

FaithfulnessMetric:
  Average Score:    0.8956
  Pass Rate:        100.00%
  Passed:           3/3

🎉 DEEPEVAL EVALUATION COMPLETE
Overall Average Score: 0.8501
Overall Pass Rate: 100.00%......................... 0.7140

🎯 EVALUATING GENERATION QUALITY
================================================================

1. Query: What is the temperature profile at 100m depth?...
   Semantic Similarity: 0.823
   Keyword Coverage: 0.800 (4/5)
   Tokens Used: 145
   Response Time: 2.34s

================================================================
📈 GENERATION METRICS SUMMARY
================================================================
AVG_SEMANTIC_SIMILARITY........................ 0.7890
AVG_KEYWORD_COVERAGE........................... 0.7600
AVG_TOKENS_PER_QUERY........................... 162.5000
AVG_RESPONSE_TIME_SECONDS...................... 2.6700

✅ Results saved to: evaluation_results/evaluation_20260131_143022.json

🎉 EVALUATION COMPLETE
```

## Advanced Usage

### Run with Custom Test File

```python
evaluator = ModelEvaluator()
await evaluator.initialize()
test_cases = evaluator.load_test_cases("custom_queries.json")
results = await evaluator.evaluate_end_to_end(test_cases)
```

### Programmatic Access

```python
from tests.evaluate_model import ModelEvaluator

evaluator = ModelEvaluator()
await evaluator.initialize()

# Evaluate specific aspects
retrieval_metrics = await evaluator.evaluate_retrieval_quality(test_cases)
generation_metrics = await evaluator.evaluate_generation_quality(test_cases)
```

## Continuous Evaluation

For production monitoring, consider:
1. Running evaluation daily/weekly on benchmark queries
2. Tracking metrics over time in a database
3. Setting up alerts for metric degradation
4. A/B testing different model configurations

## Contributing

To add new evaluation metrics:
1. Add the metric calculation to `ModelEvaluator` class
2. Update this README with metric description
3. Update `benchmark_queries.json` if new fields are needed

## Troubleshooting

**Error: OpenAI API key not found**
- Ensure `.env` file contains `OPENAI_API_KEY=sk-your-key`

**Error: No chunks retrieved**
- Check that FAISS index is populated: `data/faiss_index/float_data.index`
- Run data ingestion: `python scripts/ingest_data.py`

**Low performance scores**
- Review and update `benchmark_queries.json` with accurate expected results
- Ensure `relevant_float_ids` are correct for your dataset
- Adjust `MAX_RETRIEVAL_CHUNKS` in `.env` if needed
