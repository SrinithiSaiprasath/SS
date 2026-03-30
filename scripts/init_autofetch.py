#!/usr/bin/env python3
"""
SeaSense Auto-Fetch Initialization Script
Pre-initializes the auto-fetch system to avoid timeouts during queries
"""

import asyncio
import sys
from pathlib import Path

# Add the project root directory to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.services.argo_fetcher import ArgoAutoFetcher


async def main():
    """Initialize the auto-fetch system"""
    print("🌊 SeaSense Auto-Fetch Initialization")
    print("=" * 50)
    print("This will download and index the global Argo database (~3M profiles)")
    print("This may take 2-5 minutes depending on your internet connection.")
    print()
    
    try:
        # Initialize the fetcher
        print("🚀 Starting initialization...")
        fetcher = ArgoAutoFetcher()
        await fetcher.initialize()
        
        # Get status
        regions_info = await fetcher.get_available_regions()
        total_profiles = sum(info["profile_count"] for info in regions_info.values())
        
        print()
        print("✅ Auto-fetch system initialized successfully!")
        print(f"📊 Total profiles indexed: {total_profiles:,}")
        print(f"🌍 Regions available: {len(regions_info)}")
        print(f"💾 Database location: {fetcher.db_path}")
        print()
        print("Available regions:")
        for region_id, info in regions_info.items():
            region_name = info["name"]
            profile_count = info["profile_count"]
            print(f"  • {region_name}: {profile_count:,} profiles")
        
        print()
        print("🎉 You can now use auto-fetch queries like:")
        print("   - 'Compare Arabian Sea and Bay of Bengal temperature'")
        print("   - 'Show me North Atlantic salinity data'")
        print("   - 'What data is available near India?'")
        
    except KeyboardInterrupt:
        print("\n⏹️ Initialization cancelled by user")
        sys.exit(1)
        
    except Exception as e:
        print(f"\n❌ Initialization failed: {str(e)}")
        print("💡 Try:")
        print("   - Check your internet connection")
        print("   - Ensure you have write permissions to the data directory")
        print("   - Try running again later")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())