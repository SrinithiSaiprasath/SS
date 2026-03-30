"""
Argo Data Ingestion Script for SeaSense
Processes .nc files and creates text chunks for RAG pipeline
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import numpy as np
import pandas as pd
import xarray as xr
import structlog

# Add parent directory to path to import app modules
sys.path.append(str(Path(__file__).parent.parent))

from app.services.rag_pipeline import RAGPipeline
from app.utils.data_loader import ensure_data_directories

logger = structlog.get_logger()


class ArgoDataProcessor:
    """Process Argo oceanographic data from NetCDF files"""
    
    def __init__(self):
        self.processed_chunks_dir = Path(os.getenv("PROCESSED_CHUNKS_DIR", "./data/processed_chunks"))
        self.argo_raw_dir = Path(os.getenv("ARGO_RAW_DIR", "./data/argo_raw"))
        
        # Ensure directories exist
        self.processed_chunks_dir.mkdir(parents=True, exist_ok=True)
        self.argo_raw_dir.mkdir(parents=True, exist_ok=True)
        
        # Parameters to extract
        self.standard_parameters = [
            "TEMP", "PSAL", "PRES", "DOXY", "NITRATE", "PH_IN_SITU_TOTAL",
            "CHLA", "BBP700", "CDOM", "DOWNWELLING_PAR"
        ]
        
        # Parameter name mappings
        self.parameter_mapping = {
            "TEMP": "temperature",
            "PSAL": "salinity", 
            "PRES": "pressure",
            "DOXY": "oxygen",
            "NITRATE": "nitrate",
            "PH_IN_SITU_TOTAL": "ph",
            "CHLA": "chlorophyll_a",
            "BBP700": "backscatter",
            "CDOM": "colored_dissolved_organic_matter",
            "DOWNWELLING_PAR": "photosynthetically_available_radiation"
        }
        
        # Units mapping
        self.units_mapping = {
            "temperature": "°C",
            "salinity": "PSU", 
            "pressure": "dbar",
            "oxygen": "μmol/kg",
            "nitrate": "μmol/kg",
            "ph": "",
            "chlorophyll_a": "mg/m³",
            "backscatter": "m⁻¹",
            "colored_dissolved_organic_matter": "ppb",
            "photosynthetically_available_radiation": "μmol photons/(m²·s)"
        }
    
    async def process_argo_file(self, file_path: str) -> List[Dict[str, Any]]:
        """Process a single Argo .nc file and return data chunks"""
        logger.info(f"Processing Argo file: {file_path}")
        
        try:
            # Load NetCDF file
            ds = xr.open_dataset(file_path)
            
            # Extract metadata
            float_id = self._extract_float_id(ds, file_path)
            
            # Extract profile data
            profiles = self._extract_profiles(ds, float_id)
            
            if not profiles:
                logger.warning(f"No valid profiles found in {file_path}")
                return []
            
            # Create text chunks from profiles
            chunks = []
            for profile in profiles:
                chunk = self._create_text_chunk(profile, float_id, file_path)
                if chunk:
                    chunks.append(chunk)
            
            # Save processed chunks
            await self._save_chunks(chunks, file_path)
            
            logger.info(f"Created {len(chunks)} chunks from {file_path}")
            return chunks
            
        except Exception as e:
            logger.error(f"Failed to process {file_path}: {str(e)}")
            raise
        finally:
            try:
                ds.close()
            except:
                pass
    
    def _extract_float_id(self, ds: xr.Dataset, file_path: str) -> str:
        """Extract float ID from dataset or filename"""
        try:
            # Try to get from dataset attributes
            if 'platform_number' in ds.attrs:
                return str(ds.attrs['platform_number']).strip()
            
            # Try to get from variables
            if 'PLATFORM_NUMBER' in ds.variables:
                platform_num = ds['PLATFORM_NUMBER'].values
                
                # Handle different array structures
                if hasattr(platform_num, 'item'):
                    return str(platform_num.item()).strip()
                elif platform_num.size == 1:
                    return str(platform_num.flat[0]).strip()
                elif platform_num.ndim > 0 and len(platform_num) > 0:
                    # Try first element if it's a non-empty array
                    first_val = platform_num.flat[0] if hasattr(platform_num, 'flat') else platform_num[0]
                    return str(first_val).strip()
                else:
                    return str(platform_num).strip()
            
            # Extract from filename as fallback
            filename = Path(file_path).stem
            # Look for patterns like "4901234" in filename
            import re
            match = re.search(r'(\d{7})', filename)
            if match:
                return match.group(1)
            
            # Use filename if all else fails
            return filename
            
        except Exception as e:
            logger.warning(f"Could not extract float ID from {file_path}: {e}")
            return Path(file_path).stem
    
    def _extract_profiles(self, ds: xr.Dataset, float_id: str) -> List[Dict[str, Any]]:
        """Extract profile data from dataset"""
        profiles = []
        
        try:
            # Get dimensions
            n_prof = ds.dims.get('N_PROF', 1)
            n_levels = ds.dims.get('N_LEVELS', 0)
            
            if n_levels == 0:
                logger.warning("No level data found in dataset")
                return profiles
            
            # Extract time information
            if 'JULD' in ds.variables:
                time_data = ds['JULD'].values
            else:
                time_data = np.full(n_prof, np.datetime64('NaT'))
            
            # Extract position information
            if 'LATITUDE' in ds.variables and 'LONGITUDE' in ds.variables:
                lat_data = ds['LATITUDE'].values
                lon_data = ds['LONGITUDE'].values
            else:
                lat_data = np.full(n_prof, np.nan)
                lon_data = np.full(n_prof, np.nan)
            
            # Process each profile
            for prof_idx in range(n_prof):
                try:
                    profile = self._extract_single_profile(
                        ds, prof_idx, float_id, time_data, lat_data, lon_data
                    )
                    if profile:
                        profiles.append(profile)
                        
                except Exception as e:
                    logger.warning(f"Failed to extract profile {prof_idx}: {e}")
                    continue
            
            return profiles
            
        except Exception as e:
            logger.error(f"Failed to extract profiles: {e}")
            return profiles
    
    def _extract_single_profile(
        self, 
        ds: xr.Dataset, 
        prof_idx: int, 
        float_id: str,
        time_data: np.ndarray,
        lat_data: np.ndarray, 
        lon_data: np.ndarray
    ) -> Optional[Dict[str, Any]]:
        """Extract data from a single profile"""
        
        try:
            profile = {
                "float_id": float_id,
                "profile_index": prof_idx,
                "measurements": {}
            }
            
            # Extract time
            if prof_idx < len(time_data) and not pd.isna(time_data[prof_idx]):
                profile["time"] = pd.to_datetime(time_data[prof_idx]).isoformat()
            
            # Extract position
            if prof_idx < len(lat_data) and not np.isnan(lat_data[prof_idx]):
                profile["latitude"] = float(lat_data[prof_idx])
            if prof_idx < len(lon_data) and not np.isnan(lon_data[prof_idx]):
                profile["longitude"] = float(lon_data[prof_idx])
            
            # Extract parameter data
            for param_name in self.standard_parameters:
                if param_name in ds.variables:
                    try:
                        param_data = ds[param_name].isel(N_PROF=prof_idx)
                        
                        # Get pressure/depth data for this profile
                        if 'PRES' in ds.variables:
                            pres_data = ds['PRES'].isel(N_PROF=prof_idx)
                        else:
                            continue
                        
                        # Filter valid data points
                        valid_mask = ~np.isnan(param_data.values) & ~np.isnan(pres_data.values)
                        
                        if np.any(valid_mask):
                            clean_param = param_data.values[valid_mask]
                            clean_pres = pres_data.values[valid_mask]
                            
                            # Store parameter data
                            mapped_name = self.parameter_mapping.get(param_name, param_name.lower())
                            profile["measurements"][mapped_name] = {
                                "values": clean_param.tolist(),
                                "pressure": clean_pres.tolist(),
                                "units": self.units_mapping.get(mapped_name, ""),
                                "count": len(clean_param)
                            }
                            
                    except Exception as e:
                        logger.debug(f"Could not extract {param_name}: {e}")
                        continue
            
            # Only return profile if it has valid measurements
            if profile["measurements"]:
                return profile
            else:
                return None
                
        except Exception as e:
            logger.warning(f"Failed to process profile {prof_idx}: {e}")
            return None
    
    def _create_text_chunk(
        self, 
        profile: Dict[str, Any], 
        float_id: str, 
        source_file: str
    ) -> Optional[Dict[str, Any]]:
        """Create a text chunk from profile data"""
        
        try:
            measurements = profile.get("measurements", {})
            if not measurements:
                return None
            
            # Build descriptive text
            text_parts = []
            
            # Header with float and location info
            text_parts.append(f"Float {float_id} oceanographic measurements")
            
            if "time" in profile:
                date_str = profile["time"][:10]  # Extract date part
                text_parts.append(f"recorded on {date_str}")
            
            if "latitude" in profile and "longitude" in profile:
                lat, lon = profile["latitude"], profile["longitude"]
                text_parts.append(f"at location {lat:.3f}°N, {lon:.3f}°E")
            
            text_parts.append(".")
            
            # Add measurement summaries
            for param_name, param_data in measurements.items():
                values = param_data["values"]
                pressures = param_data["pressure"] 
                units = param_data["units"]
                
                if len(values) > 0:
                    # Calculate statistics
                    min_val = min(values)
                    max_val = max(values)
                    mean_val = sum(values) / len(values)
                    
                    min_depth = min(pressures) if pressures else 0
                    max_depth = max(pressures) if pressures else 0
                    
                    # Create description
                    param_desc = f"\n{param_name.replace('_', ' ').title()}"
                    if units:
                        param_desc += f" ({units})"
                    param_desc += f": mean {mean_val:.2f}, range {min_val:.2f} to {max_val:.2f}"
                    param_desc += f" across depths {min_depth:.0f}m to {max_depth:.0f}m"
                    param_desc += f" with {len(values)} measurements"
                    
                    text_parts.append(param_desc)
            
            # Create the chunk
            chunk_text = " ".join(text_parts)
            
            # Validate chunk text
            if not chunk_text or not chunk_text.strip():
                logger.warning(f"Empty chunk text generated for float {float_id}")
                return None
            
            chunk = {
                "float_id": float_id,
                "text": chunk_text,
                "source": Path(source_file).name,
                "profile_index": profile.get("profile_index", 0)
            }
            
            # Add metadata
            if "time" in profile:
                chunk["start_date"] = profile["time"][:10]
                chunk["end_date"] = profile["time"][:10]
            
            if "latitude" in profile:
                chunk["latitude"] = profile["latitude"]
            if "longitude" in profile:
                chunk["longitude"] = profile["longitude"]
            
            # Add parameter summaries
            chunk["parameters_available"] = list(measurements.keys())
            
            # Add regional classification (simple)
            if "latitude" in profile and "longitude" in profile:
                region = self._classify_region(profile["latitude"], profile["longitude"])
                chunk["region"] = region
            
            return chunk
            
        except Exception as e:
            logger.error(f"Failed to create text chunk: {e}")
            return None
    
    def _classify_region(self, lat: float, lon: float) -> str:
        """Simple regional classification"""
        
        # Very basic ocean basin classification
        if -180 <= lon <= -30:
            if lat >= 0:
                return "North Atlantic"
            else:
                return "South Atlantic"
        elif -30 <= lon <= 20:
            if lat >= 30:
                return "North Atlantic"
            elif lat >= 0:
                return "Tropical Atlantic"
            else:
                return "South Atlantic"
        elif 20 <= lon <= 147:
            if lat >= 0:
                return "North Indian Ocean"
            else:
                return "South Indian Ocean"
        elif 147 <= lon <= 180:
            if lat >= 0:
                return "North Pacific"
            else:
                return "South Pacific"
        else:
            return "Unknown Region"
    
    async def _save_chunks(self, chunks: List[Dict[str, Any]], source_file: str):
        """Save processed chunks to JSON file"""
        if not chunks:
            return
        
        try:
            output_filename = Path(source_file).stem + "_chunks.json"
            output_path = self.processed_chunks_dir / output_filename
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(chunks, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved {len(chunks)} chunks to {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to save chunks: {e}")
    
    async def process_all_files(self) -> List[Dict[str, Any]]:
        """Process all .nc files in the raw data directory"""
        logger.info("Processing all Argo files")
        
        nc_files = list(self.argo_raw_dir.glob("*.nc"))
        
        if not nc_files:
            logger.warning(f"No .nc files found in {self.argo_raw_dir}")
            return []
        
        all_chunks = []
        
        for nc_file in nc_files:
            try:
                chunks = await self.process_argo_file(str(nc_file))
                all_chunks.extend(chunks)
                
            except Exception as e:
                logger.error(f"Failed to process {nc_file}: {e}")
                continue
        
        logger.info(f"Processed {len(nc_files)} files, created {len(all_chunks)} chunks")
        return all_chunks


async def main():
    """Main function for running data ingestion"""
    logger.info("Starting Argo data ingestion")
    
    try:
        # Ensure data directories exist
        ensure_data_directories()
        
        # Initialize processor
        processor = ArgoDataProcessor()
        
        # Process all files
        all_chunks = await processor.process_all_files()
        
        if not all_chunks:
            logger.warning("No chunks created. Check if .nc files exist in data/argo_raw/")
            return
        
        # Initialize RAG pipeline and add chunks
        logger.info("Initializing RAG pipeline")
        rag_pipeline = RAGPipeline()
        await rag_pipeline.initialize()
        
        logger.info("Adding chunks to vector database")
        await rag_pipeline.add_chunks(all_chunks)
        
        # Get final statistics
        stats = await rag_pipeline.get_database_stats()
        
        logger.info("Data ingestion completed successfully!")
        logger.info(f"Total chunks: {stats.get('total_chunks', 0)}")
        logger.info(f"Unique floats: {stats.get('unique_floats', 0)}")
        
        if "date_range" in stats:
            date_range = stats["date_range"]
            logger.info(f"Date range: {date_range['earliest']} to {date_range['latest']}")
        
    except Exception as e:
        logger.error(f"Data ingestion failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # Configure logging for script execution
    import structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.dev.ConsoleRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    asyncio.run(main())