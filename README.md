# 🌊 SeaSense - AI-powered Querying of Argo Ocean Data

SeaSense is an agentic RAG (Retrieval-Augmented Generation) system that enables natural-language querying of Argo oceanographic float data. It retrieves relevant float data (temperature, salinity, depth, etc.), summarizes findings using OpenAI GPT-4o-mini, and returns concise textual explanations and visualizations.

## ✨ Features

- **Natural Language Queries**: Ask questions like "Show salinity variation at 1000m in the Indian Ocean (2023)"
- **Accurate Data Retrieval**: RAG pipeline with FAISS vector database and local embeddings
- **Interactive Visualizations**: Depth profiles, trajectory maps, time series, and statistical plots
- **Cost-Efficient**: Uses GPT-4o-mini with caching and optimized prompts
- **Secure**: API keys stored securely in backend only
- **Fast Response**: ~1.5-2s typical end-to-end latency (optimized with PQ)
- **Offline Support**: Pre-computed embeddings for offline operation

## 📖 Documentation

Comprehensive documentation is available in the [`docs/`](docs/) folder:

- **📁 [Project Structure](docs/PROJECT_STRUCTURE.md)** - Complete codebase organization
- **🚀 [Quick Start](docs/QUICKSTART.md)** - Get started in minutes
- **⚡ [Optimization Guide](docs/OPTIMIZATION_SUMMARY.md)** - Performance optimizations (PQ, caching)
- **🌐 [Offline Operation](docs/OFFLINE_OPERATION_GUIDE.md)** - Run without internet
- **📐 [Architecture](docs/FYP_Architecture.md)** - System design and components
- **🔧 [Setup Guides](docs/)** - Conda, Weather, Auto-fetch setup

For a complete index, see [**docs/README.md**](docs/README.md)

## 🏗️ Architecture

```
User Interface (Streamlit/Web)
        ↓
    FastAPI Backend
        ↓
RAG Pipeline (FAISS + sentence-transformers)
        ↓
   GPT-4o-mini (OpenAI API)
        ↓
Visualization Engine (Matplotlib/Folium)
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- OpenAI API key
- 4GB+ RAM (for embeddings model)

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd SeaSense
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Set up environment**
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

4. **Start the backend**
```bash
cd app
python main.py
```

5. **Launch the frontend** (in a new terminal)
```bash
streamlit run frontend/SeaSense_app.py
```

6. **Visit the application**
   - Frontend: http://localhost:8501
   - API Documentation: http://localhost:8000/docs

## 📊 Data Ingestion

### Option 1: Upload via Web Interface

1. Go to the Streamlit interface
2. Use the sidebar "Upload Argo .nc files" section
3. Select your NetCDF files and click "Upload & Process"

### Option 2: Manual File Placement

1. Place Argo .nc files in `data/argo_raw/`
2. Click "Process Local Files" in the web interface
   
   OR run the script directly:
```bash
python scripts/ingest_data.py
```

### Option 3: API Upload

```bash
curl -X POST "http://localhost:8000/api/v1/ingest/upload" \
  -F "files=@your_argo_file.nc"
```

## 🤖 Auto-Fetch (Recommended)

SeaSense can automatically download relevant Argo data based on your queries!

### First-Time Setup

**Option 1: Initialize via Web Interface**
1. Start SeaSense
2. Enable "Auto-fetch relevant data" in the sidebar
3. Click "🚀 Initialize Auto-Fetch"
4. Wait 2-3 minutes for the Argo index to download

**Option 2: Initialize via Command Line**
```bash
# Pre-initialize to avoid timeouts
python scripts/init_autofetch.py
```

### Troubleshooting Timeouts

If you get "Auto-fetch attempt failed: Read timed out", try:

1. **Pre-initialize the system:**
   ```bash
   python scripts/init_autofetch.py
   ```

2. **Or use the web interface:**
   - Click "🚀 Initialize Auto-Fetch" before making queries
   - Wait for "✅ Auto-fetch system initialized successfully!"

3. **Check system status:**
   - Click "📊 Check Status" to verify readiness

### Supported Regions

- **Arabian Sea** - queries: "arabian sea", "mumbai", "west india"
- **Bay of Bengal** - queries: "bay of bengal", "chennai", "east india"  
- **North Atlantic** - queries: "north atlantic", "gulf stream", "europe"
- **South Atlantic** - queries: "south atlantic", "brazil", "south africa"
- **North Pacific** - queries: "north pacific", "california", "japan"
- **South Pacific** - queries: "south pacific", "australia", "new zealand"
- **Southern Ocean** - queries: "southern ocean", "antarctica"
- **Mediterranean** - queries: "mediterranean", "med sea", "italy"

## 🔍 Usage Examples

### Natural Language Queries

**Temperature Analysis:**
- "What is the average temperature at 1000m depth?"
- "Show temperature profiles in the North Atlantic"
- "Compare surface temperatures between different floats"

**Salinity Studies:**
- "How does salinity vary with depth in the Pacific?"
- "Show salinity trends over the last year"
- "What are the salinity gradients near the equator?"

**Spatial Analysis:**
- "Display float trajectories on a map"
- "What data is available in the Indian Ocean?"
- "Show measurements between 40°N and 50°N latitude"

**Temporal Analysis:**
- "Compare 2022 vs 2023 temperature data"
- "Show seasonal variations in ocean properties"
- "What trends do you see in recent data?"

### Visualization Requests

- "Create a depth profile plot for temperature"
- "Show float trajectories on an interactive map"
- "Generate a time series of salinity measurements"
- "Compare temperature vs salinity scatter plot"
- "Display statistical summaries of all parameters"

## 🛠️ API Endpoints

### Core Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/query` | POST | Main natural language query processing |
| `/api/v1/visualize` | POST | Generate visualizations |
| `/api/v1/ingest/local` | POST | Process local .nc files |
| `/api/v1/ingest/upload` | POST | Upload and process files |
| `/health` | GET | System health check |

### Query API Example

```python
import requests

query_data = {
    "query": "What is the temperature range at 500m depth?",
    "max_results": 5,
    "include_visualization": True
}

response = requests.post(
    "http://localhost:8000/api/v1/query",
    json=query_data
)

result = response.json()
print(result["answer"])
```

### Visualization API Example

```python
viz_data = {
    "query": "temperature depth profile",
    "plot_type": "depth_profile",
    "metrics": ["temperature"],
    "title": "Temperature vs Depth Profile"
}

response = requests.post(
    "http://localhost:8000/api/v1/visualize",
    json=viz_data
)

result = response.json()
print(f"Plot URL: {result['plot_url']}")
```

## 📁 Project Structure

```
SeaSense/
├── app/
│   ├── main.py                 # FastAPI application
│   ├── routes/
│   │   ├── query.py           # Query processing endpoints
│   │   ├── visualize.py       # Visualization endpoints
│   │   └── ingest.py          # Data ingestion endpoints
│   ├── services/
│   │   ├── rag_pipeline.py    # RAG and vector database
│   │   ├── llm_client.py      # OpenAI integration
│   │   ├── visualization.py   # Plot generation
│   │   └── cache_manager.py   # Caching system
│   └── utils/
│       ├── data_loader.py     # Data utilities
│       └── prompt_builder.py  # LLM prompt construction
├── scripts/
│   └── ingest_data.py         # Data processing script
├── frontend/
│   └── SeaSense_app.py       # Streamlit interface
├── data/                      # Data directories (auto-created)
│   ├── argo_raw/             # Raw .nc files
│   ├── processed_chunks/     # Processed data
│   ├── faiss_index/          # Vector database
│   └── plots/                # Generated visualizations
├── requirements.txt
├── .env.example
└── README.md
```

## ⚙️ Configuration

Key environment variables in `.env`:

```bash
# Required
OPENAI_API_KEY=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

# Optional (with defaults)
LLM_MODEL=gpt-4o-mini
LLM_TEMPERATURE=0.3
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
MAX_RETRIEVAL_CHUNKS=3
PORT=8000
DEBUG=True
```

## 🎨 Visualization Types

| Type | Description | Example Query |
|------|-------------|---------------|
| **Depth Profile** | Parameter vs depth | "Show temperature profile by depth" |
| **Trajectory Map** | Float paths on map | "Display float trajectories" |
| **Time Series** | Parameter over time | "Temperature trends over 2023" |
| **Comparison** | Two parameters plotted | "Temperature vs salinity plot" |
| **Statistical** | Distributions and summaries | "Statistical summary of all data" |

## 🔧 Advanced Usage

### Custom Filters

```python
query_data = {
    "query": "Show temperature data",
    "filters": {
        "region": "North Atlantic",
        "date_range": {"min": "2023-01-01", "max": "2023-12-31"},
        "depth_range": {"min": 0, "max": 2000}
    }
}
```

### Programmatic Access

```python
from app.services.rag_pipeline import RAGPipeline
from app.services.llm_client import LLMClient

# Initialize services
rag = RAGPipeline()
llm = LLMClient()

# Retrieve and analyze data
chunks = await rag.retrieve_relevant_chunks("ocean temperature")
response = await llm.analyze_query_and_generate_response(
    "What's the temperature trend?", 
    chunks
)
```

## 💡 Data Sources

SeaSense works with Argo oceanographic data:

- **Source**: https://data-argo.ifremer.fr
- **Format**: NetCDF (.nc) files
- **Parameters**: Temperature, Salinity, Pressure, Oxygen, pH, etc.
- **Coverage**: Global ocean, 2000+ active floats
- **Resolution**: ~10-day cycles, 0-2000m depth profiles

### Sample Data Files

For testing, you can download sample files:
```bash
# Example URLs (replace with actual Argo data)
wget https://data-argo.ifremer.fr/dac/coriolis/4901234/4901234_prof.nc
```

## 🐛 Troubleshooting

### Common Issues

**"No relevant data found"**
- Check if data has been ingested: `/api/v1/ingest/status`
- Try broader search terms
- Verify .nc files are valid Argo data

**Slow responses**
- Increase `MAX_RETRIEVAL_CHUNKS` in environment
- Enable Redis caching: `USE_REDIS_CACHE=True`
- Check available memory for embedding model

**Visualization errors**
- Ensure matplotlib backend is configured for server use
- Check plot directory permissions: `data/plots/`
- Verify data has required fields (lat/lon for maps)

**API connection issues**
- Confirm backend is running on correct port
- Check CORS settings in main.py
- Verify firewall/network configuration

### Debug Mode

Enable detailed logging:
```bash
export DEBUG=True
export LOG_LEVEL=DEBUG
python app/main.py
```

### Health Checks

Monitor system status:
```bash
curl http://localhost:8000/health
curl http://localhost:8000/api/v1/ingest/status
```

## 📈 Performance Optimization

### Embedding Model

For faster startup, use a smaller model:
```bash
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2  # Default, balanced
EMBEDDING_MODEL=sentence-transformers/paraphrase-MiniLM-L6-v2  # Faster
```

### Caching

Enable Redis for production:
```bash
# Install Redis
sudo apt-get install redis-server  # Linux
brew install redis                 # macOS

# Configure in .env
USE_REDIS_CACHE=True
REDIS_URL=redis://localhost:6379/0
```

### Batch Processing

Process multiple files efficiently:
```python
# Use the batch ingestion script
python scripts/ingest_data.py --batch-size 10 --parallel
```

## 🚀 Deployment

### Local Development
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Production Deployment

**Using Docker** (recommended):
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Using systemd**:
```ini
[Unit]
Description=SeaSense API
After=network.target

[Service]
Type=simple
User=SeaSense
WorkingDirectory=/path/to/SeaSense
ExecStart=/path/to/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

### Cloud Platforms

**Railway**:
- Connect GitHub repository
- Set environment variables
- Deploy automatically

**Render**:
- Web service from GitHub
- Add environment variables
- Configure build/start commands

**Heroku**:
```bash
git push heroku main
heroku config:set OPENAI_API_KEY=your-key
```

## 📊 Monitoring

### Token Usage Tracking

Monitor OpenAI API usage:
```python
# Get usage statistics
response = requests.get("http://localhost:8000/api/v1/usage-stats")
print(response.json())
```

### Performance Metrics

Key metrics to monitor:
- Query response time
- Token consumption
- Cache hit rate
- Vector database size
- Active user sessions

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make changes and add tests
4. Commit: `git commit -m "Add feature"`
5. Push: `git push origin feature-name`
6. Create a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt
pip install pytest black flake8

# Run tests
pytest tests/

# Format code
black app/ scripts/ frontend/

# Lint code
flake8 app/ scripts/ frontend/
```

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **Argo Program**: For providing global oceanographic data
- **OpenAI**: For GPT-4o-mini API
- **Sentence Transformers**: For embedding models
- **FAISS**: For efficient vector search
- **FastAPI & Streamlit**: For web framework and UI

## 📞 Support

- **Documentation**: Check this README and `/docs` endpoint
- **Issues**: Open a GitHub issue
- **Discussions**: Use GitHub Discussions for questions
- **API Reference**: Visit `/docs` or `/redoc` when running

## 🔮 Roadmap

- [ ] Real-time data ingestion from Argo servers
- [ ] Advanced spatial filtering and region detection
- [ ] Multi-language support for queries
- [ ] Export capabilities (PDF reports, data downloads)
- [ ] Integration with other oceanographic databases
- [ ] Mobile app interface
- [ ] Machine learning model for anomaly detection
- [ ] Collaborative features and data sharing

---

**Happy Querying! 🌊**

Built with ❤️ for oceanographic research and education.