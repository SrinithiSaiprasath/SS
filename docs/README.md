# SeaSense Documentation

**AI-Powered Querying of Argo Ocean Data**

## Overview

SeaSense is a Retrieval-Augmented Generation (RAG) system for querying oceanographic data from Argo floats. It combines vector search, LLM generation, and data visualization to provide intelligent answers about ocean conditions.

## Documentation Index

### � Project Organization
- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) - Complete codebase structure and file organization- [CLEANUP_SUMMARY.md](CLEANUP_SUMMARY.md) - Recent codebase cleanup documentation
### �🚀 Getting Started
- [QUICKSTART.md](QUICKSTART.md) - Quick start guide
- [OPTIMIZATION_QUICKSTART.md](OPTIMIZATION_QUICKSTART.md) - Quick start for optimized setup
- [README.md](../README.md) - Main project README

### 📐 Architecture
- [Architecture.md](Architecture.md) - System architecture diagram (Excalidraw)
- [FYP_Architecture.md](FYP_Architecture.md) - Detailed architecture with forecasting components
- [concepts.md](concepts.md) - Core RAG concepts and design
- [RAG_Concepts_Study_Guide.md](RAG_Concepts_Study_Guide.md) - Comprehensive RAG study guide

### ⚡ Performance & Optimization
- [OPTIMIZATION_SUMMARY.md](OPTIMIZATION_SUMMARY.md) - Complete optimization guide (PQ, caching, speed)
- [OFFLINE_OPERATION_GUIDE.md](OFFLINE_OPERATION_GUIDE.md) - Offline operation and embedding strategies
- [EVALUATION_FIXES_SUMMARY.md](EVALUATION_FIXES_SUMMARY.md) - Evaluation system fixes and improvements
- [REFACTORING_SUMMARY.md](REFACTORING_SUMMARY.md) - Code refactoring history

### 🔧 Setup & Configuration
- [CONDA_SETUP.md](CONDA_SETUP.md) - Conda environment setup
- [WEATHER_SETUP.md](WEATHER_SETUP.md) - Weather integration setup
- [AUTO_FETCH_GUIDE.md](AUTO_FETCH_GUIDE.md) - Automatic Argo data fetching guide

## System Architecture

### Core Components

#### 1. Data Layer
- **Argo Float Data**: NetCDF files with oceanographic measurements
- **FAISS Vector Index**: 384-dimensional embeddings for semantic search
- **Metadata Storage**: JSON files with chunk metadata

#### 2. Processing Layer
- **Data Loaders** (`app/utils/data_loader.py`): Load and parse NetCDF files
- **Chunking Engine** (`scripts/ingest_data.py`): Split data into semantic chunks
- **Embedding Model**: sentence-transformers/all-MiniLM-L6-v2

#### 3. Retrieval Layer
- **RAG Pipeline** (`app/services/rag_pipeline.py`):
  - Vector search with FAISS
  - Query caching with TTL (1-hour default)
  - Lazy embedding model loading (saves 4s startup)
  - Normalized cosine similarity scoring

#### 4. Generation Layer
- **LLM Client** (`app/services/llm_client.py`):
  - GPT-4o-mini with temperature=0.3
  - Optimized prompts (49% token reduction)
  - Async OpenAI client

- **Prompt Builder** (`app/utils/prompt_builder.py`):
  - System prompt: 30 words (82% reduction from 167)
  - Chunk formatting: 300 char limit per chunk
  - User prompt: 34 words (61% reduction from 88)

#### 5. API Layer
- **FastAPI** (`app/main.py`):
  - Rate limiting with SlowAPI
  - CORS middleware
  - Lazy service initialization
  - Centralized dependency injection

#### 6. Visualization Layer
- **Visualization Service** (`app/services/visualization.py`):
  - Temperature/salinity plots
  - Trajectory maps
  - Time series analysis

### Configuration

Centralized configuration in `app/core/config.py`:
- Settings class with type validation
- Environment variable management
- Optimized defaults for production

### Dependencies

Singleton pattern in `app/core/dependencies.py`:
- Global RAG pipeline instance
- Global LLM client instance
- Global cache manager instance
- Automatic cleanup on shutdown

### Error Handling

Custom exception hierarchy in `app/core/exceptions.py`:
- `SeaSenseException` (base)
- `ConfigurationError`
- `DataNotFoundError`
- `ProcessingError`
- `ValidationError`
- `ExternalServiceError`
- `RateLimitError`

## Performance Optimizations

### Token Usage
- **Before**: 1,346 tokens/query average
- **Target**: 600 tokens/query (49% reduction)
- **Method**: Optimized prompts, truncated chunks

### Response Time
- **Before**: 10.38s average
- **Current**: 7.25s average (30% improvement)
- **Target**: <5s
- **Method**: Prompt optimization, lazy loading

### Retrieval Quality
- **Precision@5**: 0.40
- **Recall@5**: 0.217
- **MRR**: 0.40
- **F1 Score**: 0.281

### Caching
- Query result caching with MD5 hashing
- 1-hour TTL (configurable)
- Automatic cache cleanup at 100 entries
- 30-50% reduction in API calls for repeated queries

## Folder Structure

```
floatchat/
├── app/
│   ├── core/               # NEW: Centralized config & dependencies
│   │   ├── config.py       # Settings with validation
│   │   ├── dependencies.py # Singleton service management
│   │   └── exceptions.py   # Custom error hierarchy
│   ├── routes/             # API endpoints
│   │   ├── query.py        # Query endpoint
│   │   ├── visualize.py    # Visualization endpoint
│   │   ├── ingest.py       # Data ingestion endpoint
│   │   └── auto_fetch.py   # Auto-fetch endpoint
│   ├── services/           # Business logic
│   │   ├── rag_pipeline.py # Vector search & retrieval
│   │   ├── llm_client.py   # LLM generation
│   │   ├── cache_manager.py# Response caching
│   │   ├── argo_fetcher.py # Argo data fetching
│   │   └── visualization.py# Plot generation
│   └── utils/              # Helper functions
│       ├── data_loader.py  # NetCDF parsing
│       └── prompt_builder.py# Prompt templates
├── data/
│   ├── argo_raw/           # Raw NetCDF files
│   ├── processed_chunks/   # Chunked JSON data
│   ├── faiss_index/        # FAISS index + metadata
│   └── plots/              # Generated visualizations
├── tests/
│   ├── evaluation/         # NEW: Model evaluation scripts
│   │   ├── evaluate_model.py      # Custom metrics
│   │   ├── evaluate_deepeval.py   # DeepEval metrics
│   │   └── benchmark_queries.json # Test queries
│   ├── unit/               # NEW: Unit tests (to be added)
│   └── integration/        # NEW: Integration tests (to be added)
├── docs/                   # NEW: Consolidated documentation
│   ├── README.md           # This file
│   ├── Architecture.md     # System diagrams
│   └── FYP_Architecture.md # Detailed architecture
├── scripts/
│   └── ingest_data.py      # Data ingestion script
└── frontend/
    └── floatchat_app.py    # Streamlit UI
```

## Environment Variables

Key configuration in `.env`:

```bash
# LLM Configuration
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
TEMPERATURE=0.3
LLM_MAX_TOKENS=800          # Optimized from 2000

# Embedding Configuration
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
MAX_RETRIEVAL_CHUNKS=3

# Optimization Settings
CHUNK_TEXT_LIMIT=300        # Truncate chunks to 300 chars
ENABLE_QUERY_CACHE=True     # Enable query caching
CACHE_TTL_SECONDS=3600      # 1-hour cache TTL

# Paths
FAISS_INDEX_DIR=./data/faiss_index
PROCESSED_CHUNKS_DIR=./data/processed_chunks
ARGO_RAW_DIR=./data/argo_raw
PLOTS_DIR=./data/plots

# Server
DEBUG=True
LOG_FORMAT=console
```

## Evaluation

### Running Evaluations

```powershell
cd FloatChat/floatchat
python tests/evaluation/evaluate_model.py
python tests/evaluation/evaluate_deepeval.py
```

### Metrics

#### Retrieval Metrics (Custom)
- **Precision@5**: Relevant floats / Retrieved floats
- **Recall@5**: Relevant floats / Total relevant floats
- **Mean Reciprocal Rank (MRR)**: 1 / rank of first relevant float
- **F1 Score**: Harmonic mean of precision and recall

#### Generation Metrics (DeepEval)
- **Faithfulness**: Factual accuracy vs. retrieved context
- **Answer Relevancy**: Relevance to query
- **Contextual Recall**: Coverage of ground truth
- **Contextual Precision**: Precision of context usage
- **Contextual Relevancy**: Relevance of retrieved context
- **Hallucination**: Detecting fabricated information

### Benchmark Queries

10 test queries in `tests/evaluation/benchmark_queries.json`:
- General queries (e.g., "What is the temperature in the Arctic?")
- Float-specific queries (e.g., "Show me data from float 1902734")
- Region-specific queries (e.g., "What is the salinity in the North Atlantic?")
- Time-based queries (e.g., "Show me recent measurements")

## Development

### Adding New Features

1. **Add configuration** in `app/core/config.py`
2. **Create service** in `app/services/`
3. **Add dependency** in `app/core/dependencies.py`
4. **Create route** in `app/routes/`
5. **Write tests** in `tests/unit/` or `tests/integration/`
6. **Update documentation**

### Code Style

- Type hints for all functions
- Structured logging with structlog
- Async/await for I/O operations
- Error handling with custom exceptions
- Docstrings for all public methods

### Testing Strategy

- **Unit tests**: Test individual functions/classes
- **Integration tests**: Test API endpoints and services
- **Evaluation tests**: Test model performance metrics
- **Load tests**: Test system under load

## Deployment

### Prerequisites
- Python 3.12+
- OpenAI API key
- 2GB+ disk space for data

### Installation

```powershell
cd FloatChat/floatchat
python -m venv .venv
.venv\Scripts\Activate
pip install -r requirements.txt
```

### Running

```powershell
# Backend
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Frontend
streamlit run frontend/floatchat_app.py
```

## References

- [Argo Float Program](https://argo.ucsd.edu/)
- [FAISS Documentation](https://github.com/facebookresearch/faiss)
- [Sentence Transformers](https://www.sbert.net/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [DeepEval](https://docs.confident-ai.com/)

## Contributing

1. Create feature branch
2. Make changes with tests
3. Run evaluation to verify performance
4. Submit pull request with metrics

## License

[Add your license here]
