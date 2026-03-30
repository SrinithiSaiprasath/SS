"""
Argo Data Auto-Fetcher Service
Automatically downloads relevant Argo data based on user queries
"""

import os
import asyncio
import aiohttp
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, timedelta
import structlog
import geopandas as gpd
from shapely.geometry import Point, Polygon
import sqlite3
import json

logger = structlog.get_logger()


class ArgoAutoFetcher:
    """Automatically fetch Argo data based on geographic queries"""
    
    def __init__(self):
        self.index_url = "https://data-argo.ifremer.fr/ar_index_global_prof.txt"
        # Use HTTPS endpoints for file downloads (prioritize working endpoints)
        self.http_roots = [
            "https://usgodae.org/pub/outgoing/argo/dac",  # Working endpoint
            "https://data-argo.ifremer.fr/dac"  # Backup (may have issues)
        ]
        
        # Local storage paths
        self.data_dir = Path(os.getenv("DATA_DIR", "./data"))
        self.index_cache_dir = self.data_dir / "argo_index"
        self.argo_raw_dir = self.data_dir / "argo_raw"
        
        # Database for fast geographic queries
        self.db_path = self.index_cache_dir / "argo_index.db"
        
        # Geographic regions
        self.regions = self._define_geographic_regions()
        
        # Cache settings
        self.index_cache_hours = int(os.getenv("ARGO_INDEX_CACHE_HOURS", "24"))
        self.max_files_per_query = int(os.getenv("MAX_AUTO_FETCH_FILES", "10"))
        
        # Ensure directories exist
        self.index_cache_dir.mkdir(parents=True, exist_ok=True)
        self.argo_raw_dir.mkdir(parents=True, exist_ok=True)
    
    def _define_geographic_regions(self) -> Dict[str, Dict]:
        """Define geographic regions with bounding boxes"""
        return {
            "arabian_sea": {
                "name": "Arabian Sea",
                "bounds": {"north": 24.0, "south": 10.0, "east": 78.0, "west": 60.0},
                "keywords": ["arabian sea", "arabian", "mumbai", "karachi", "west india"]
            },
            "bay_of_bengal": {
                "name": "Bay of Bengal",
                "bounds": {"north": 22.0, "south": 5.0, "east": 100.0, "west": 80.0},
                "keywords": ["bay of bengal", "bengal", "chennai", "kolkata", "east india", "bangladesh"]
            },
            "north_atlantic": {
                "name": "North Atlantic",
                "bounds": {"north": 70.0, "south": 0.0, "east": 0.0, "west": -80.0},
                "keywords": ["north atlantic", "gulf stream", "labrador", "europe", "greenland"]
            },
            "south_atlantic": {
                "name": "South Atlantic",
                "bounds": {"north": 0.0, "south": -60.0, "east": 20.0, "west": -70.0},
                "keywords": ["south atlantic", "brazil", "argentina", "south africa", "cape town"]
            },
            "north_pacific": {
                "name": "North Pacific",
                "bounds": {"north": 65.0, "south": 0.0, "east": -120.0, "west": 120.0},
                "keywords": ["north pacific", "california", "japan", "kuroshio", "alaska"]
            },
            "south_pacific": {
                "name": "South Pacific",
                "bounds": {"north": 0.0, "south": -60.0, "east": -70.0, "west": 120.0},
                "keywords": ["south pacific", "australia", "new zealand", "chile", "tahiti"]
            },
            "southern_ocean": {
                "name": "Southern Ocean",
                "bounds": {"north": -50.0, "south": -90.0, "east": 180.0, "west": -180.0},
                "keywords": ["southern ocean", "antarctica", "antarctic", "ross sea"]
            },
            "mediterranean": {
                "name": "Mediterranean Sea",
                "bounds": {"north": 46.0, "south": 30.0, "east": 37.0, "west": -6.0},
                "keywords": ["mediterranean", "med sea", "italy", "spain", "greece", "turkey"]
            }
        }
    
    async def initialize(self):
        """Initialize the fetcher system"""
        logger.info("Initializing Argo Auto-Fetcher...")
        
        try:
            # Check if index needs updating
            if await self._needs_index_update():
                await self._download_and_process_index()
            else:
                logger.info("Using cached Argo index")
            
            logger.info("Argo Auto-Fetcher initialized successfully")
            
        except Exception as e:
            logger.error("Failed to initialize Argo Auto-Fetcher", error=str(e))
            raise
    
    async def _needs_index_update(self) -> bool:
        """Check if the index cache needs updating"""
        if not self.db_path.exists():
            return True
        
        try:
            # Check file age
            file_age = datetime.now() - datetime.fromtimestamp(self.db_path.stat().st_mtime)
            return file_age > timedelta(hours=self.index_cache_hours)
        except:
            return True
    
    async def _download_and_process_index(self):
        """Download and process the Argo index file"""
        logger.info("Downloading Argo global index...")
        
        try:
            # Create connector with SSL verification disabled (Windows compatibility)
            connector = aiohttp.TCPConnector(ssl=False)
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(self.index_url) as response:
                    if response.status == 200:
                        content = await response.text()
                        await self._process_index_content(content)
                    else:
                        raise Exception(f"Failed to download index: {response.status}")
        
        except Exception as e:
            logger.error("Failed to download Argo index", error=str(e))
            raise
    
    async def _process_index_content(self, content: str):
        """Process the downloaded index content and store in database"""
        logger.info("Processing Argo index content...")
        
        try:
            # Parse the CSV-like content
            lines = content.strip().split('\n')
            
            # Find header line
            header_line = None
            for i, line in enumerate(lines):
                if line.startswith('file,date,latitude'):
                    header_line = i
                    break
            
            if header_line is None:
                raise Exception("Could not find header in index file")
            
            # Process data lines
            data_lines = lines[header_line + 1:]
            
            # Create database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS argo_profiles (
                    id INTEGER PRIMARY KEY,
                    file_path TEXT UNIQUE,
                    date TEXT,
                    latitude REAL,
                    longitude REAL,
                    ocean TEXT,
                    profiler_type TEXT,
                    institution TEXT,
                    date_update TEXT,
                    region TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create spatial index
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_location ON argo_profiles(latitude, longitude)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_region ON argo_profiles(region)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_date ON argo_profiles(date)
            ''')
            
            # Process in batches
            batch_size = 10000
            batch = []
            
            logger.info(f"Processing {len(data_lines)} profile records...")
            
            for i, line in enumerate(data_lines):
                if not line.strip() or line.startswith('#'):
                    continue
                
                try:
                    parts = line.split(',')
                    if len(parts) >= 8:
                        file_path = parts[0]
                        date = parts[1]
                        latitude = float(parts[2])
                        longitude = float(parts[3])
                        ocean = parts[4]
                        profiler_type = parts[5]
                        institution = parts[6]
                        date_update = parts[7]
                        
                        # Determine region
                        region = self._classify_coordinate_region(latitude, longitude)
                        
                        batch.append((
                            file_path, date, latitude, longitude, ocean,
                            profiler_type, institution, date_update, region
                        ))
                        
                        if len(batch) >= batch_size:
                            cursor.executemany('''
                                INSERT OR REPLACE INTO argo_profiles 
                                (file_path, date, latitude, longitude, ocean, profiler_type, institution, date_update, region)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ''', batch)
                            batch = []
                            
                            if i % 50000 == 0:
                                logger.info(f"Processed {i:,} records...")
                
                except (ValueError, IndexError) as e:
                    logger.debug(f"Skipping malformed line: {line[:100]}...")
                    continue
            
            # Insert remaining batch
            if batch:
                cursor.executemany('''
                    INSERT OR REPLACE INTO argo_profiles 
                    (file_path, date, latitude, longitude, ocean, profiler_type, institution, date_update, region)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', batch)
            
            conn.commit()
            conn.close()
            
            # Get final count
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM argo_profiles")
            total_records = cursor.fetchone()[0]
            conn.close()
            
            logger.info(f"Argo index processed successfully: {total_records:,} profiles indexed")
            
        except Exception as e:
            logger.error("Failed to process index content", error=str(e))
            raise
    
    def _classify_coordinate_region(self, lat: float, lon: float) -> str:
        """Classify coordinates into predefined regions"""
        for region_id, region_info in self.regions.items():
            bounds = region_info["bounds"]
            if (bounds["south"] <= lat <= bounds["north"] and
                bounds["west"] <= lon <= bounds["east"]):
                return region_id
        return "other"
    
    async def find_relevant_files(self, user_query: str, max_files: Optional[int] = None) -> List[Dict[str, Any]]:
        """Find relevant Argo files based on user query with date range filtering"""
        if max_files is None:
            max_files = self.max_files_per_query
        
        logger.info(f"Finding relevant files for query: {user_query}")
        
        try:
            # Extract geographic intent from query
            regions = self._extract_regions_from_query(user_query.lower())
            
            if not regions:
                logger.warning("No geographic regions identified in query")
                return []
            
            # Extract date range from query
            date_range = self._extract_date_range_from_query(user_query.lower())
            logger.info(f"Extracted date range from query '{user_query}': {date_range}")
            
            # Query database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build query for multiple regions with optional date filtering
            region_conditions = " OR ".join(["region = ?" for _ in regions])
            query_params = regions.copy()
            
            if date_range:
                query = f'''
                    SELECT file_path, date, latitude, longitude, region, ocean
                    FROM argo_profiles 
                    WHERE ({region_conditions}) AND date BETWEEN ? AND ?
                    ORDER BY date DESC
                    LIMIT ?
                '''
                query_params.extend([date_range['start'], date_range['end']])
                logger.info(f"Filtering by date range: {date_range['start']} to {date_range['end']}")
            else:
                query = f'''
                    SELECT file_path, date, latitude, longitude, region, ocean
                    FROM argo_profiles 
                    WHERE ({region_conditions})
                    ORDER BY date DESC
                    LIMIT ?
                '''
            
            query_params.append(max_files)
            cursor.execute(query, query_params)
            results = cursor.fetchall()
            conn.close()
            
            # Format results
            files = []
            for row in results:
                files.append({
                    "file_path": row[0],
                    "date": row[1],
                    "latitude": row[2],
                    "longitude": row[3],
                    "region": row[4],
                    "ocean": row[5],
                    "download_url": f"{self.http_roots[0]}/{row[0]}"
                })
            
            logger.info(f"Found {len(files)} relevant files for regions: {regions}")
            if date_range:
                logger.info(f"Applied date filter: {date_range['start']} to {date_range['end']}")
            else:
                logger.info("No date range specified, using most recent data")
            return files
            
        except Exception as e:
            logger.error("Failed to find relevant files", error=str(e))
            return []
    
    def _extract_regions_from_query(self, query: str) -> List[str]:
        """Extract geographic regions from user query using keyword matching"""
        found_regions = []
        
        for region_id, region_info in self.regions.items():
            for keyword in region_info["keywords"]:
                if keyword in query:
                    found_regions.append(region_id)
                    break
        
        # Remove duplicates while preserving order
        return list(dict.fromkeys(found_regions))
    
    def _extract_date_range_from_query(self, query_text: str) -> Optional[Dict[str, str]]:
        """Extract date range from user query text"""
        import re
        
        # Pattern to match various date formats and ranges
        patterns = [
            # "September 2025", "October of 2024", etc.
            r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(?:of\s+)?(\d{4})',
            # "from 2020 to 2021", "2020 - 2021", "2020-2021"
            r'(?:from\s+)?(\d{4})\s*(?:to|-)\s*(\d{4})',
            # "in 2020", "during 2021" 
            r'(?:in|during)\s+(\d{4})',
            # "2020 2021" (space separated years)
            r'(\d{4})\s+(\d{4})',
            # Single year mentions "pressure of arabian sea from 2020"
            r'from\s+(\d{4})',
            # "since 2020", "after 2020"
            r'(?:since|after)\s+(\d{4})',
            # "before 2021", "until 2021"  
            r'(?:before|until)\s+(\d{4})'
        ]
        
        # Month name to number mapping
        months = {
            'january': '01', 'february': '02', 'march': '03', 'april': '04',
            'may': '05', 'june': '06', 'july': '07', 'august': '08',
            'september': '09', 'october': '10', 'november': '11', 'december': '12'
        }
        
        for pattern in patterns:
            matches = re.findall(pattern, query_text, re.IGNORECASE)
            if matches:
                match = matches[0]
                if isinstance(match, tuple) and len(match) == 2:
                    # Check if first element is a month name
                    if match[0].lower() in months:
                        # "September 2025" format
                        month_name, year = match
                        month_num = months[month_name.lower()]
                        # Get last day of month
                        import calendar
                        last_day = calendar.monthrange(int(year), int(month_num))[1]
                        return {
                            'start': f"{year}{month_num}01000000",
                            'end': f"{year}{month_num}{last_day:02d}235959"
                        }
                    else:
                        # Year range
                        start_year, end_year = match
                        return {
                            'start': f"{start_year}0101000000",  # Format: YYYYMMDDHHMMSS
                            'end': f"{end_year}1231235959"
                        }
                elif isinstance(match, str):
                    # Single year or special cases
                    year = match
                    if 'since' in query_text or 'after' in query_text:
                        # From year to current
                        current_year = datetime.now().year
                        return {
                            'start': f"{year}0101000000",
                            'end': f"{current_year}1231235959"
                        }
                    elif 'before' in query_text or 'until' in query_text:
                        # From beginning to year
                        return {
                            'start': "19970101000000",  # Argo program start
                            'end': f"{year}1231235959"
                        }
                    else:
                        # Single year - full year range
                        return {
                            'start': f"{year}0101000000", 
                            'end': f"{year}1231235959"
                        }
        
        return None
    
    async def auto_fetch_and_process(self, user_query: str) -> Dict[str, Any]:
        """Automatically fetch and process relevant Argo data based on user query"""
        logger.info(f"Auto-fetching data for query: {user_query}")
        
        try:
            # Find relevant files
            relevant_files = await self.find_relevant_files(user_query)
            
            if not relevant_files:
                return {
                    "success": False,
                    "message": "No relevant Argo data found for your query",
                    "files_found": 0
                }
            
            # Download files
            downloaded_files = []
            for file_info in relevant_files[:self.max_files_per_query]:
                try:
                    local_path = await self._download_file(file_info)
                    if local_path:
                        downloaded_files.append({
                            "local_path": str(local_path),
                            "region": file_info["region"],
                            "coordinates": [file_info["latitude"], file_info["longitude"]],
                            "date": file_info["date"]
                        })
                except Exception as e:
                    logger.warning(f"Failed to download {file_info['file_path']}: {e}")
                    continue
            
            if len(downloaded_files) == 0:
                return {
                    "success": False,
                    "message": f"Found {len(relevant_files)} relevant files but could not download any. This may be due to network issues or server availability.",
                    "files_found": len(relevant_files),
                    "files_downloaded": 0,
                    "suggestion": "Try again later or use manual file upload from https://data-argo.ifremer.fr/"
                }
            
            return {
                "success": True,
                "message": f"Successfully downloaded {len(downloaded_files)} Argo files",
                "files_found": len(relevant_files),
                "files_downloaded": len(downloaded_files),
                "downloaded_files": downloaded_files,
                "regions_covered": list(set([f["region"] for f in downloaded_files]))
            }
            
        except Exception as e:
            logger.error("Failed to auto-fetch data", error=str(e))
            return {
                "success": False,
                "message": f"Error during auto-fetch: {str(e)}",
                "files_found": 0
            }
    
    async def _download_file(self, file_info: Dict[str, Any]) -> Optional[Path]:
        """Download a single Argo NetCDF file"""
        try:
            # Create local filename
            filename = Path(file_info["file_path"]).name
            local_path = self.argo_raw_dir / filename
            
            # Skip if already exists
            if local_path.exists():
                logger.debug(f"File already exists: {filename}")
                return local_path
            
            # Download from HTTP endpoint
            download_url = file_info["download_url"]
            
            # Configure session with proper timeouts and headers
            timeout = aiohttp.ClientTimeout(total=60, connect=10)
            headers = {
                'User-Agent': 'SeaSense/1.0 (Argo Data Auto-Fetcher)'
            }
            
            # Try multiple HTTP roots if first fails (SSL disabled for Windows compatibility)
            connector = aiohttp.TCPConnector(ssl=False)
            async with aiohttp.ClientSession(timeout=timeout, headers=headers, connector=connector) as session:
                last_error = None
                
                for i, http_root in enumerate(self.http_roots):
                    if i > 0:  # Try alternative URL
                        download_url = f"{http_root}/{file_info['file_path']}"
                    
                    try:
                        async with session.get(download_url) as response:
                            if response.status == 200:
                                content = await response.read()
                                with open(local_path, 'wb') as f:
                                    f.write(content)
                                logger.info(f"Downloaded: {filename}")
                                return local_path
                            else:
                                last_error = f"HTTP {response.status}"
                                logger.debug(f"Failed to download {filename} from {http_root}: HTTP {response.status}")
                                continue  # Try next server
                    
                    except Exception as e:
                        last_error = str(e)
                        logger.debug(f"Error downloading {filename} from {http_root}: {e}")
                        continue  # Try next server
                
                # If all servers failed
                logger.warning(f"Failed to download {filename} from all servers. Last error: {last_error}")
                return None
        
        except Exception as e:
            logger.error(f"Error downloading {file_info.get('file_path', 'unknown')}: {e}")
            return None
    
    async def test_download_capability(self) -> Dict[str, Any]:
        """Test if we can successfully download Argo files"""
        test_file_path = "coriolis/1902734/profiles/R1902734_001.nc"
        
        for http_root in self.http_roots:
            test_url = f"{http_root}/{test_file_path}"
            
            try:
                timeout = aiohttp.ClientTimeout(total=10, connect=5)
                headers = {'User-Agent': 'SeaSense/1.0 (Connection Test)'}
                
                # SSL disabled for Windows compatibility
                connector = aiohttp.TCPConnector(ssl=False)
                async with aiohttp.ClientSession(timeout=timeout, headers=headers, connector=connector) as session:
                    async with session.head(test_url) as response:
                        if response.status == 200:
                            return {
                                "success": True,
                                "working_endpoint": http_root,
                                "test_url": test_url,
                                "file_size": response.headers.get('content-length', 'Unknown')
                            }
            
            except Exception as e:
                logger.debug(f"Test failed for {http_root}: {e}")
                continue
        
        return {
            "success": False,
            "error": "No working download endpoints found",
            "tested_endpoints": self.http_roots
        }

    async def get_available_regions(self) -> Dict[str, Any]:
        """Get statistics about available regions in the database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT region, COUNT(*) as count, 
                       MIN(latitude) as min_lat, MAX(latitude) as max_lat,
                       MIN(longitude) as min_lon, MAX(longitude) as max_lon
                FROM argo_profiles 
                GROUP BY region 
                ORDER BY count DESC
            ''')
            
            results = cursor.fetchall()
            conn.close()
            
            regions_info = {}
            for row in results:
                region_id = row[0]
                regions_info[region_id] = {
                    "name": self.regions.get(region_id, {}).get("name", region_id),
                    "profile_count": row[1],
                    "bounds": {
                        "lat_range": [row[2], row[3]],
                        "lon_range": [row[4], row[5]]
                    }
                }
            
            return regions_info
            
        except Exception as e:
            logger.error("Failed to get region statistics", error=str(e))
            return {}


# Example usage functions for integration
async def auto_fetch_for_query(query: str) -> Dict[str, Any]:
    """Helper function to auto-fetch data for a query"""
    fetcher = ArgoAutoFetcher()
    await fetcher.initialize()
    return await fetcher.auto_fetch_and_process(query)


async def get_region_capabilities() -> Dict[str, Any]:
    """Helper function to get available regions"""
    fetcher = ArgoAutoFetcher()
    await fetcher.initialize()
    return await fetcher.get_available_regions()