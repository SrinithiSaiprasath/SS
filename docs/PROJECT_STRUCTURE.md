# 📁 SeaSense Project Structure

This document provides a comprehensive overview of the SeaSense codebase organization.

---

## 🌳 Directory Tree

```
floatchat/
├── .env                          # Environment variables (API keys, config)
├── README.md                     # Main project README
├── requirements.txt              # Python dependencies
├── environment.yml               # Conda environment specification
│
├── app/                          # 🚀 Main application code
│   ├── __init__.py
│   ├── main.py                   # FastAPI application entry point
│   │
│   ├── core/                     # Core configuration
│   │   ├── __init__.py
│   │   ├── config.py             # Centralized settings
│   │   ├── dependencies.py       # Dependency injection
│   │   └── exceptions.py         # Custom exceptions
│   │
│   ├── routes/                   # API endpoints
│   │   ├── __init__.py
│   │   ├── query.py              # Query endpoint (main RAG)
│   │   ├── ingest.py             # Data ingestion endpoints
│   │   ├── visualize.py          # Visualization endpoints
│   │   └── auto_fetch.py         # Auto-fetch Argo data
│   │
│   ├── services/                 # Business logic
│   │   ├── __init__.py
│   │   ├── rag_pipeline.py       # RAG pipeline (FAISS + embeddings)
│   │   ├── llm_client.py         # OpenAI GPT-4o-mini client
│   │   ├── visualization.py      # Plot generation
│   │   ├── cache_manager.py      # Query caching
│   │   └── argo_fetcher.py       # Argo data fetcher
│   │
│   └── utils/                    # Utilities
│       ├── __init__.py
│       ├── data_loader.py        # NetCDF file loading
│       └── prompt_builder.py     # LLM prompt construction
│
├── frontend/                     # 🎨 Streamlit web interface
│   ├── floatchat_app.py          # Main Streamlit app
│   ├── README.md                 # Frontend documentation
│   └── start_frontend.bat        # Windows startup script
│
├── scripts/                      # 🔧 Utility scripts
│   ├── ingest_data.py            # Manual data ingestion
│   ├── benchmark_retrieval.py    # Performance benchmarking
│   ├── export_embeddings.py      # Export embeddings for offline
│   ├── rebuild_pq_index.py       # Rebuild FAISS index with PQ
│   └── init_autofetch.py         # Initialize auto-fetch system
│
├── docs/                         # 📖 Documentation
│   ├── README.md                 # Documentation index
│   │
│   ├── Getting Started/
│   │   ├── QUICKSTART.md         # Quick start guide
│   │   └── OPTIMIZATION_QUICKSTART.md  # Optimized setup guide
│   │
│   ├── Architecture/
│   │   ├── Architecture.md       # System architecture diagram
│   │   ├── FYP_Architecture.md   # Detailed architecture
│   │   ├── concepts.md           # Core RAG concepts
│   │   └── RAG_Concepts_Study_Guide.md  # Comprehensive study guide
│   │
│   ├── Performance/
│   │   ├── OPTIMIZATION_SUMMARY.md      # Complete optimization guide
│   │   ├── OFFLINE_OPERATION_GUIDE.md   # Offline operation strategy
│   │   └── REFACTORING_SUMMARY.md       # Refactoring history
│   │
│   ├── Setup/
│   │   ├── CONDA_SETUP.md        # Conda environment setup
│   │   ├── WEATHER_SETUP.md      # Weather integration
│   │   └── AUTO_FETCH_GUIDE.md   # Auto-fetch configuration
│   │
│   └── Fixes/
│       └── EVALUATION_FIXES_SUMMARY.md  # Evaluation fixes
│
├── tests/                        # 🧪 Test suite
│   ├── __init__.py
│   ├── README.md                 # Testing documentation
│   ├── requirements_deepeval.txt # Testing dependencies
│   ├── test_llm_response.py      # LLM response tests
│   │
│   ├── unit/                     # Unit tests
│   ├── integration/              # Integration tests
│   └── evaluation/               # Evaluation tests
│       └── EVALUATION_GUIDE.md
│
├── data/                         # 💾 Data storage
│   ├── argo_raw/                 # Raw NetCDF files
│   ├── processed_chunks/         # Processed data chunks
│   ├── faiss_index/              # FAISS vector index
│   │   ├── float_data.index      # PQ-optimized index
│   │   ├── chunks_metadata.json  # Chunk metadata
│   │   └── chunk_texts.pkl       # Chunk texts
│   ├── offline_backup/           # Offline embeddings backup
│   └── plots/                    # Generated visualizations
│
├── evaluation_results/           # 📊 Evaluation outputs
│   └── *.json                    # Evaluation results
│
├── .streamlit/                   # Streamlit configuration
├── .git/                         # Git repository
├── .deepeval/                    # DeepEval cache
│
└── Batch Scripts/
    ├── start.bat                 # Windows start script
    ├── start.sh                  # Linux/Mac start script
    ├── setup_conda.bat           # Windows conda setup
    └── setup_conda.py            # Conda environment creator
```

---

## 📋 File Descriptions

### Core Application (`app/`)

#### **main.py**
- FastAPI application initialization
- CORS configuration
- Route registration
- Startup/shutdown events

#### **core/config.py**
- Centralized configuration management
- Environment variable loading
- Type-safe settings
- Path management

#### **routes/**
- **query.py**: Main RAG query endpoint (`/api/v1/query`)
- **ingest.py**: Data upload and processing (`/api/v1/ingest`)
- **visualize.py**: Visualization generation (`/api/v1/visualize`)
- **auto_fetch.py**: Automatic Argo data fetching (`/api/v1/auto-fetch`)

#### **services/rag_pipeline.py**
- FAISS index management
- Embedding generation (sentence-transformers)
- Product Quantization (PQ) for 4-8x faster search
- Query caching (1-hour TTL)
- Semantic similarity search

#### **services/llm_client.py**
- OpenAI GPT-4o-mini integration
- Async API calls
- Token usage tracking
- Response parsing and validation

#### **utils/data_loader.py**
- NetCDF file parsing
- Data validation and cleaning
- Chunk creation from float data

---

## 🎯 Key Features by Module

### 1. **RAG Pipeline** (`services/rag_pipeline.py`)
- **Vector Search**: FAISS with Product Quantization
- **Embeddings**: sentence-transformers/all-MiniLM-L6-v2 (384-dim)
- **Caching**: Query-level caching with TTL
- **Performance**: 15-25ms average retrieval (4-8x faster with PQ)

### 2. **LLM Integration** (`services/llm_client.py`)
- **Model**: GPT-4o-mini (cost-efficient)
- **Temperature**: 0.2 (focused responses)
- **Timeout**: 30 seconds
- **Response Time**: ~1-2 seconds

### 3. **Data Ingestion** (`scripts/ingest_data.py`)
- **Format**: NetCDF (Argo float data)
- **Chunking**: Semantic chunking by depth/time
- **Indexing**: Automatic FAISS index update

### 4. **Auto-Fetch** (`services/argo_fetcher.py`)
- **Source**: Argo Global Data Assembly Center
- **Strategy**: Query-based intelligent fetching
- **Regions**: Atlantic, Pacific, Indian Ocean
- **Format**: NetCDF files

---

## 🔧 Configuration Files

### **.env**
```env
# API Keys
OPENAI_API_KEY=sk-...

# RAG Configuration
MAX_RETRIEVAL_CHUNKS=16
USE_PQ_INDEX=True
PQ_SUBQUANTIZERS=8
PQ_NBITS=8

# LLM Configuration
LLM_MODEL=gpt-4o-mini
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=800

# Paths
DATA_DIR=./data
FAISS_INDEX_DIR=./data/faiss_index
```

### **requirements.txt**
Main dependencies:
- `fastapi` - Web framework
- `streamlit` - Frontend
- `sentence-transformers` - Embeddings
- `faiss-cpu` - Vector search
- `openai` - LLM client
- `xarray` - NetCDF parsing
- `plotly` - Visualizations

---

## 📊 Data Flow

### Query Flow
```
User Query (Streamlit)
    ↓
FastAPI Backend (/api/v1/query)
    ↓
RAG Pipeline (retrieve_relevant_chunks)
    ↓
├── Cache Check (query_cache)
├── Embedding Generation (sentence-transformers)
├── FAISS Search (PQ index, top-k=16)
└── Chunk Filtering & Ranking
    ↓
LLM Client (GPT-4o-mini)
    ↓
├── Prompt Building (prompt_builder)
├── OpenAI API Call (async)
└── Response Parsing (JSON)
    ↓
Visualization (if requested)
    ↓
Response to User
```

### Ingestion Flow
```
NetCDF Files (argo_raw/)
    ↓
Data Loader (parse NetCDF)
    ↓
Chunking Engine (semantic chunks)
    ↓
├── Extract metadata (lat, lon, date, depth)
├── Create text representations
└── Generate embeddings
    ↓
FAISS Index (add vectors)
    ↓
Save to Disk
├── float_data.index (PQ index)
├── chunks_metadata.json
└── chunk_texts.pkl
```

---

## 🚀 Performance Optimizations

### 1. **Product Quantization (PQ)**
- Location: `services/rag_pipeline.py`
- Speedup: 4-8x faster retrieval
- Memory: 75% less
- Configuration: 8 subquantizers, 8 bits

### 2. **Query Caching**
- Location: `services/rag_pipeline.py`
- TTL: 1 hour (configurable)
- Speedup: 27x for cache hits

### 3. **Fixed Retrieval Chunks**
- Location: `frontend/floatchat_app.py`
- Value: 16 chunks (fixed, no UI control)
- Benefit: Consistent, optimal results

### 4. **LLM Optimizations**
- Lower temperature (0.2)
- Timeout (30s)
- Reduced max tokens (800)
- Max retries: 2

---

## 🧪 Testing

### Structure
```
tests/
├── unit/           # Unit tests for individual components
├── integration/    # Integration tests for API endpoints
└── evaluation/     # LLM response evaluation (DeepEval)
```

### Running Tests
```bash
# Unit tests
pytest tests/unit/

# Integration tests
pytest tests/integration/

# Evaluation
python tests/test_llm_response.py
```

---

## 📖 Documentation Organization

### By Purpose

| Category | Files | Purpose |
|----------|-------|---------|
| **Getting Started** | QUICKSTART.md, OPTIMIZATION_QUICKSTART.md | Initial setup guides |
| **Architecture** | Architecture.md, FYP_Architecture.md, concepts.md | System design |
| **Performance** | OPTIMIZATION_SUMMARY.md, OFFLINE_OPERATION_GUIDE.md | Speed & efficiency |
| **Setup** | CONDA_SETUP.md, WEATHER_SETUP.md, AUTO_FETCH_GUIDE.md | Environment & features |
| **Reference** | RAG_Concepts_Study_Guide.md | In-depth learning |

---

## 🔄 Development Workflow

### 1. **Adding New Features**
1. Update `app/routes/` for new endpoints
2. Add business logic to `app/services/`
3. Update `frontend/floatchat_app.py` for UI
4. Add tests to `tests/`
5. Update documentation in `docs/`

### 2. **Optimizing Performance**
1. Profile with `scripts/benchmark_retrieval.py`
2. Adjust PQ settings in `.env`
3. Tune cache TTL
4. Monitor LLM token usage

### 3. **Data Management**
1. Place raw data in `data/argo_raw/`
2. Run `scripts/ingest_data.py`
3. Verify index with `scripts/benchmark_retrieval.py`
4. Backup with `scripts/export_embeddings.py`

---

## 🎯 Entry Points

### For Users
- **Web Interface**: `streamlit run frontend/floatchat_app.py`
- **API**: `http://localhost:8000/docs`

### For Developers
- **Backend**: `python -m app.main` or `uvicorn app.main:app --reload`
- **Ingestion**: `python scripts/ingest_data.py`
- **Benchmarking**: `python scripts/benchmark_retrieval.py`
- **Testing**: `pytest tests/`

### For Deployment
- **Docker**: (TBD)
- **Production**: Use `start.sh` or `start.bat`

---

## 📦 Dependencies Overview

### Core
- **FastAPI**: Web framework
- **Streamlit**: Frontend
- **OpenAI**: LLM client

### RAG Stack
- **sentence-transformers**: Embeddings
- **faiss-cpu**: Vector search
- **numpy**: Numerical operations

### Data Processing
- **xarray**: NetCDF parsing
- **pandas**: Data manipulation
- **netCDF4**: File I/O

### Visualization
- **plotly**: Interactive plots
- **matplotlib**: Static plots
- **folium**: Maps

### Testing
- **pytest**: Test framework
- **deepeval**: LLM evaluation

---

## 🔍 Where to Find Things

| Task | Location |
|------|----------|
| Change API routes | `app/routes/` |
| Modify RAG logic | `app/services/rag_pipeline.py` |
| Update LLM prompts | `app/utils/prompt_builder.py` |
| Adjust UI | `frontend/floatchat_app.py` |
| Add documentation | `docs/` |
| Run benchmarks | `scripts/benchmark_retrieval.py` |
| Configure settings | `.env` |
| Add tests | `tests/` |

---

## 🆘 Troubleshooting

### Common Issues

| Problem | Check | Solution |
|---------|-------|----------|
| Slow retrieval | PQ enabled? | Run `scripts/rebuild_pq_index.py` |
| Missing data | Index built? | Run `scripts/ingest_data.py` |
| LLM errors | API key set? | Check `.env` |
| Import errors | Dependencies? | `pip install -r requirements.txt` |

---

**Last Updated**: 2026-02-13  
**Structure Version**: 2.0 (Optimized & Cleaned)
