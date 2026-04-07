"""
Test database connection and verify tables
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from sqlalchemy import inspect
from app.db.session import engine
from app.core.config import settings


def test_database_connection():
    """Test database connection and list tables"""
    
    print("Testing database connection...")
    print(f"Database URL: {settings.DATABASE_URL.split('@')[1]}")  # Hide password
    print()
    
    try:
        # Test connection
        with engine.connect() as conn:
            print("✅ Database connection successful!")
        
        # List tables
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        print(f"\n📋 Found {len(tables)} tables:")
        for table in sorted(tables):
            print(f"   - {table}")
        
        # Expected tables
        expected_tables = [
            'users',
            'conversations',
            'messages',
            'feedback_events',
            'knowledge_base_entries',
            'escalations',
            'audit_logs',
            'system_settings',
            'alembic_version'  # Alembic tracking table
        ]
        
        print(f"\n🔍 Verification:")
        for table in expected_tables:
            if table in tables:
                print(f"   ✅ {table}")
            else:
                print(f"   ❌ {table} - MISSING!")
        
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed!")
        print(f"   Error: {e}")
        return False


if __name__ == "__main__":
    success = test_database_connection()
    sys.exit(0 if success else 1)