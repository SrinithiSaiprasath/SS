"""
Export Embeddings for Offline Backup
Copies FAISS index and metadata to a backup directory for offline operation
"""

import shutil
from pathlib import Path
import json

def export_embeddings():
    """Export all embeddings and index files for offline use"""
    
    # Paths
    project_root = Path(__file__).parent.parent
    faiss_dir = project_root / "data" / "faiss_index"
    output_dir = project_root / "data" / "offline_backup"
    
    # Create backup directory
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("🔧 Exporting embeddings for offline use...")
    print(f"Source: {faiss_dir}")
    print(f"Destination: {output_dir}")
    
    # Files to export
    files_to_copy = [
        "float_data.index",
        "chunks_metadata.json",
        "chunk_texts.pkl"
    ]
    
    total_size = 0
    copied_files = []
    
    for filename in files_to_copy:
        source = faiss_dir / filename
        destination = output_dir / filename
        
        if source.exists():
            shutil.copy2(source, destination)
            file_size = destination.stat().st_size
            total_size += file_size
            copied_files.append(filename)
            print(f"✅ Copied {filename} ({file_size / 1024 / 1024:.2f} MB)")
        else:
            print(f"⚠️  Skipped {filename} (not found)")
    
    # Create manifest
    manifest = {
        "exported_at": str(Path(__file__).stat().st_mtime),
        "files": copied_files,
        "total_size_mb": round(total_size / 1024 / 1024, 2),
        "instructions": "Use these files to restore the index for offline operation"
    }
    
    manifest_path = output_dir / "manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\n✅ Export complete!")
    print(f"📊 Total size: {total_size / 1024 / 1024:.2f} MB")
    print(f"📁 Files exported: {len(copied_files)}")
    print(f"📄 Manifest saved: {manifest_path}")
    print(f"\n💡 You can now run SeaSense offline for retrieval!")
    print("   (LLM requires internet unless using local model like Ollama)")

if __name__ == "__main__":
    export_embeddings()
