# 🌊 SeaSense - Conda Setup Guide

## Quick Setup with Conda

### Method 1: Using environment.yml (Recommended)

1. **Create the conda environment:**
```bash
conda env create -f environment.yml
```

2. **Activate the environment:**
```bash
conda activate SeaSense
```

3. **Setup configuration:**
```bash
python setup_conda.py
```

4. **Add your OpenAI API key to .env file:**
```bash
# Edit the .env file and replace:
OPENAI_API_KEY=sk-your-openai-api-key-here
```

### Method 2: Manual Setup

1. **Create conda environment:**
```bash
conda create -n SeaSense python=3.9 -y
conda activate SeaSense
```

2. **Install core packages via conda:**
```bash
conda install -c conda-forge fastapi uvicorn pandas numpy scipy matplotlib plotly seaborn xarray netcdf4 -y
```

3. **Install remaining packages via pip:**
```bash
pip install openai sentence-transformers faiss-cpu streamlit python-dotenv pydantic structlog
pip install python-multipart slowapi httpx aiofiles redis folium
```

4. **Setup configuration:**
```bash
python setup_conda.py
```

## 🚀 Running SeaSense

### Option 1: Using Start Scripts

**Windows:**
```cmd
conda activate SeaSense
start.bat
```

**Linux/macOS:**
```bash
conda activate SeaSense
./start.sh
```

### Option 2: Manual Start

1. **Start Backend (Terminal 1):**
```bash
conda activate SeaSense
python app/main.py
```

2. **Start Frontend (Terminal 2):**
```bash
conda activate SeaSense
streamlit run frontend/SeaSense_app.py
```

## 📊 Adding Sample Data

1. **Download Argo data files (.nc format) from:**
   - https://data-argo.ifremer.fr
   - Example: https://data-argo.ifremer.fr/dac/coriolis/4901234/4901234_prof.nc

2. **Place files in:**
```
data/argo_raw/your_file.nc
```

3. **Process data via web interface or API:**
   - Web: Go to http://localhost:8501 and use "Process Local Files"
   - API: POST to http://localhost:8000/api/v1/ingest/local

## 🔍 Verify Installation

**Check conda environment:**
```bash
conda list
```

**Test backend:**
```bash
curl http://localhost:8000/health
```

**Test Python imports:**
```python
python -c "import fastapi, streamlit, sentence_transformers, openai; print('✅ All imports successful')"
```

## 🛠️ Troubleshooting

### Common Issues:

**"Module not found" errors:**
```bash
conda activate SeaSense
pip install --upgrade pip
pip install -r requirements.txt
```

**FAISS installation issues:**
```bash
conda install -c conda-forge faiss-cpu
# or
pip install faiss-cpu --no-cache-dir
```

**Sentence-transformers model download:**
```python
# Run once to download models
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
```

**Port already in use:**
```bash
# Change ports in .env file:
PORT=8001  # for backend
# Streamlit will auto-select available port
```

### Environment Management:

**List environments:**
```bash
conda env list
```

**Remove environment (if needed):**
```bash
conda deactivate
conda env remove -n SeaSense
```

**Export environment:**
```bash
conda env export > environment_backup.yml
```

## 📁 Project Structure

```
SeaSense/
├── environment.yml        # Conda environment definition
├── setup_conda.py        # Conda-specific setup script  
├── start.bat             # Windows start script
├── start.sh              # Linux/macOS start script
├── .env.example          # Environment template
├── app/                  # FastAPI backend
├── frontend/             # Streamlit interface
├── data/                 # Data directories
└── README.md            # Full documentation
```

## 🎯 Next Steps

1. **Activate environment:** `conda activate SeaSense`
2. **Configure API key:** Edit `.env` file
3. **Add sample data:** Place .nc files in `data/argo_raw/`
4. **Start services:** Run `start.bat` (Windows) or `./start.sh` (Linux/macOS)
5. **Open browser:** Visit http://localhost:8501

## 📚 Usage Examples

Once running, try these queries in the web interface:

- "What temperature data is available?"
- "Show salinity profiles by depth"
- "Create a map of float trajectories"
- "Compare temperatures between different floats"
- "Display statistical summary of all measurements"

## 🌐 Access URLs

- **Frontend (Streamlit):** http://localhost:8501
- **Backend API:** http://localhost:8000
- **API Documentation:** http://localhost:8000/docs
- **Alternative API Docs:** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/health