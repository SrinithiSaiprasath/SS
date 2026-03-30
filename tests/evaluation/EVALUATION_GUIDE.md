# DeepEval Evaluation Guide

## Overview
The DeepEval evaluation script now runs all test cases in one go and provides a comprehensive summary at the end.

## Features

### 🎯 Batch Evaluation
- Evaluates all test cases from `benchmark_queries.json` in a single run
- Shows aggregate metrics across all test cases
- Provides detailed breakdown by metric

### 📊 Summary Report
The script now provides:
1. **Overall Performance**: Average score and pass rate across all metrics
2. **Metrics Breakdown**: Detailed scores for each metric type
3. **Test Case Summary**: Pass/fail status for each test case

## Usage

### Basic Run (Recommended)
```bash
python FloatChat/floatchat/tests/evaluation/evaluate_deepeval.py
```
This will:
- Run all test cases from benchmark_queries.json
- Show minimal progress (just "✅" for each test case)
- Display comprehensive summary at the end

### Verbose Mode
```bash
python FloatChat/floatchat/tests/evaluation/evaluate_deepeval.py --verbose
```
Shows detailed progress for each metric evaluation on each test case.

### Limited Run (for testing)
```bash
python FloatChat/floatchat/tests/evaluation/evaluate_deepeval.py --limit 3
```
Evaluates only the first 3 test cases (useful for quick testing).

## Output

### Console Summary
```
🎉 DEEPEVAL EVALUATION COMPLETE
================================================================================

📊 Summary:
   Total Test Cases: 10
   Metrics Evaluated: 4

🏆 Overall Performance:
   Overall Average Score: 0.8234
   Overall Pass Rate: 75.00%

📋 Detailed Metrics Breakdown:
Metric                         Avg Score    Pass Rate    Passed/Total
--------------------------------------------------------------------------------
✅ AnswerRelevancyMetric       0.8500      80.00%      8/10
✅ FaithfulnessMetric          0.8200      75.00%      7/10
⚠️  ContextualRelevancyMetric  0.7800      70.00%      7/10
✅ HallucinationMetric         0.8400      75.00%      7/10

📝 Test Case Summary:
✅ TC1: What is the temperature profile at 100m depth? (4/4 metrics passed)
⚠️  TC2: Show me salinity data from the Indian Ocean (3/4 metrics passed)
✅ TC3: What are the latest measurements from float... (4/4 metrics passed)
...
```

### JSON Output
Detailed results are saved to `evaluation_results/deepeval_YYYYMMDD_HHMMSS.json` containing:
- All individual test case results
- Metric scores and reasons
- Aggregate statistics
- Model configuration

## Metrics Evaluated

1. **AnswerRelevancyMetric**: How relevant is the answer to the query?
2. **FaithfulnessMetric**: Is the answer faithful to the retrieved context?
3. **ContextualRelevancyMetric**: Is the retrieved context relevant?
4. **HallucinationMetric**: Does the answer contain hallucinations?

## Test Cases

Edit [benchmark_queries.json](benchmark_queries.json) to add/modify test cases. Each query should have:
- `id`: Unique identifier
- `query`: The question to ask
- `category`: Type of query (statistical, geographical, etc.)
- `expected_answer`: Expected response
- `relevant_float_ids`: Related float IDs

## Tips

- **For Quick Testing**: Use `--limit 3` to test with just a few cases
- **For Debugging**: Use `--verbose` to see detailed progress
- **For Production**: Run without flags to get clean summary output
- **Check Results**: Always review the JSON file for detailed analysis
