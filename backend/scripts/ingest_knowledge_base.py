"""
Script to ingest knowledge base into ChromaDB
Run this after placing your Excel/CSV file in the correct location
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.services.knowledge_base_service import knowledge_base_service
from app.services.chromadb_service import chromadb_service


def main():
    """Ingest knowledge base"""
    
    print("=" * 60)
    print("🔧 RIG Knowledge Base Ingestion")
    print("=" * 60)
    
    # Check current count
    current_count = chromadb_service.count()
    print(f"\n📊 Current ChromaDB document count: {current_count}")
    
    # Ask if user wants to reset
    if current_count > 0:
        response = input("\n⚠️  ChromaDB already has documents. Reset collection? (yes/no): ")
        reset = response.lower() in ['yes', 'y']
    else:
        reset = False
    
    # Ingest
    print("\n🚀 Starting ingestion...")
    try:
        count = knowledge_base_service.ingest_from_file(reset=reset)
        
        print("\n" + "=" * 60)
        print(f"✅ SUCCESS!")
        print(f"📊 Ingested {count} fault cases into ChromaDB")
        print("=" * 60)
        
        # Verify
        final_count = chromadb_service.count()
        print(f"\n✔️  Verification: ChromaDB now contains {final_count} documents")
        
    except FileNotFoundError:
        print("\n" + "=" * 60)
        print("❌ ERROR: Knowledge base file not found!")
        print("=" * 60)
        print("\n📝 Please ensure your Excel/CSV file is at:")
        print(f"   {knowledge_base_service.kb_path}")
        print("\nOr you can create a sample file for testing.")
        
    except Exception as e:
        print(f"\n❌ Error during ingestion: {e}")
        raise


if __name__ == "__main__":
    main()