# SeaSense Auto-Fetch Feature

## 🚀 **What is Auto-Fetch?**

SeaSense can now **automatically download relevant Argo oceanographic data** based on your natural language queries! No more manual file hunting - just ask your question and SeaSense finds the data you need.

## 🌊 **How It Works**

### **1. Intelligent Query Analysis**
```
User Query: "Compare Arabian Sea and Bay of Bengal temperature"
                    ↓
SeaSense analyzes and identifies:
- Geographic regions: Arabian Sea, Bay of Bengal  
- Parameters needed: Temperature data
- Coordinates: Arabian Sea (15°N-23°N, 68°E-75°E)
                Bay of Bengal (10°N-21°N, 85°E-95°E)
```

### **2. Automatic Data Discovery**
```
SeaSense searches 3+ million Argo profiles:
- Downloads global index: ar_index_global_prof.txt
- Builds local database with coordinates
- Finds relevant NetCDF files by location
```

### **3. Smart Download & Processing**  
```
Downloads relevant .nc files → Processes into chunks → Indexes with RAG → Ready for AI analysis
```

## 🎯 **Supported Query Types**

### **Geographic Comparisons**
- *"Compare Arabian Sea and Bay of Bengal salinity"*
- *"Show temperature differences between Atlantic and Pacific"*
- *"Mediterranean Sea vs North Sea data"*

### **Regional Analysis**
- *"What temperature data is available near India?"*
- *"Show me North Atlantic profiles from 2023"*
- *"Get Southern Ocean data for analysis"*

### **Parameter-Specific Queries**
- *"Find high-salinity regions globally"*
- *"Show deep water temperature profiles"*
- *"Compare surface vs deep ocean temperatures"*

## 📍 **Supported Regions**

SeaSense recognizes these geographic regions:

| Region | Keywords | Coordinates |
|--------|----------|-------------|
| **Arabian Sea** | arabian sea, arabian, mumbai, west india | 10°N-24°N, 60°E-78°E |
| **Bay of Bengal** | bay of bengal, bengal, chennai, east india | 5°N-22°N, 80°E-100°E |
| **North Atlantic** | north atlantic, gulf stream, europe | 0°N-70°N, 80°W-0°E |
| **South Atlantic** | south atlantic, brazil, south africa | 60°S-0°N, 70°W-20°E |
| **North Pacific** | north pacific, california, japan | 0°N-65°N, 120°E-120°W |
| **South Pacific** | south pacific, australia, new zealand | 60°S-0°N, 120°E-70°W |
| **Southern Ocean** | southern ocean, antarctica | 90°S-50°S, Global |
| **Mediterranean** | mediterranean, med sea, italy, spain | 30°N-46°N, 6°W-37°E |

## 🔧 **API Endpoints**

### **1. Smart Fetch & Query**
```bash
POST /api/v1/auto-fetch/smart-fetch
```
**Purpose**: One-shot fetch + process + query
**Parameters**: 
- `user_query`: Natural language question
- `max_files`: Maximum files to download (default: 5)

**Example Response**:
```json
{
  "success": true,
  "message": "Successfully fetched and processed 3 files",
  "fetch_result": {
    "files_downloaded": 3,
    "regions_covered": ["arabian_sea", "bay_of_bengal"]
  },
  "processing_results": [
    {"file": "R5903248_001.nc", "chunks_created": 45, "region": "arabian_sea"}
  ],
  "query_results": {
    "chunks_found": 3,
    "results": [...],
  }
}
```

### **2. Preview Query Results**
```bash
POST /api/v1/auto-fetch/preview?query=temperature+arabian+sea
```
**Purpose**: See what files would be fetched (without downloading)

### **3. Available Regions**
```bash
GET /api/v1/auto-fetch/regions
```
**Purpose**: Get all regions with data counts and coverage

### **4. System Status**
```bash
GET /api/v1/auto-fetch/status
```
**Purpose**: Check if auto-fetch system is ready

## 🎮 **Usage Examples**

### **Example 1: Regional Comparison**
```python
# User asks: "Compare temperature between Arabian Sea and Bay of Bengal"

# SeaSense automatically:
# 1. Identifies regions: arabian_sea, bay_of_bengal
# 2. Searches 3M+ profiles, finds ~50 relevant files  
# 3. Downloads 5 most recent files from each region
# 4. Processes temperature data into searchable chunks
# 5. Uses RAG to find relevant data
# 6. Generates AI-powered comparison analysis
```

### **Example 2: Parameter Analysis**
```python
# User asks: "Show me deep water salinity in the North Atlantic"

# SeaSense automatically:
# 1. Identifies: region=north_atlantic, parameter=salinity, depth=deep
# 2. Finds files with pressure > 1000 dbar in North Atlantic
# 3. Downloads and processes relevant profiles
# 4. Extracts deep water measurements
# 5. Provides analysis with visualizations
```

## ⚙️ **Configuration Options**

### **Environment Variables**
```bash
# Auto-fetch settings
ARGO_INDEX_CACHE_HOURS=24        # How often to refresh index
MAX_AUTO_FETCH_FILES=10          # Max files per query
ENABLE_AUTO_FETCH=true           # Enable/disable feature

# Index source
ARGO_INDEX_URL="https://data-argo.ifremer.fr/ar_index_global_prof.txt"
```

### **Frontend Controls**
```python
# In Streamlit interface:
auto_fetch_enabled = st.checkbox("🤖 Auto-fetch relevant data", value=True)

# When enabled:
# - SeaSense automatically finds and downloads data
# - Processes and indexes for immediate querying
# - Shows progress and results in real-time
```

## 📊 **Performance & Limitations**

### **Performance**
- **Index Download**: ~30 seconds (3M+ records, done daily)
- **File Search**: <1 second (local SQLite database)
- **File Download**: 2-10 seconds per file (~1-5MB each)
- **Processing**: 5-15 seconds per file (NetCDF → text chunks)

### **Current Limitations**
- **Max Files**: 10 files per query (configurable)
- **File Size**: Individual files up to ~50MB
- **Geographic Coverage**: Pre-defined regions only
- **Update Frequency**: Index refreshed every 24 hours

### **Data Coverage**
- **Total Profiles**: 3,235,064+ (as of Oct 2024)
- **Time Range**: 1997 - present
- **Geographic Coverage**: Global oceans
- **Parameters**: Temperature, Salinity, Pressure + Bio-Argo when available

## 🚀 **Getting Started**

1. **Start SeaSense** with auto-fetch enabled (default)
2. **Ask any geographic ocean question**
3. **Watch SeaSense automatically find and download relevant data**
4. **Get AI-powered analysis with real oceanographic data**

### **Example First Query**:
```
"What temperature data do you have from the Indian Ocean?"
```

SeaSense will:
- Find Indian Ocean Argo profiles
- Download recent relevant files  
- Process and index the data
- Provide a comprehensive answer about available temperature data
- Enable follow-up queries like depth profiles, trends, comparisons

## 💡 **Tips for Best Results**

1. **Be Geographic**: Include location names for better auto-fetch results
2. **Specify Parameters**: Mention "temperature", "salinity", etc.  
3. **Use Comparisons**: "Compare X and Y" triggers multi-region fetching
4. **Be Patient**: First query to a new region takes longer (downloading data)
5. **Follow Up**: Once data is fetched, subsequent queries are lightning fast

---

**SeaSense Auto-Fetch**: Bringing the world's ocean data to your fingertips! 🌊🤖