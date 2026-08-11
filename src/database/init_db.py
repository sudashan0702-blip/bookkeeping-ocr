"""
Initialize Database
Creates all tables in the database
"""

from src.database.models import Base
from src.database.connection import engine, test_connection
import sys


def init_database():
    """Create all tables"""
    print("=" * 70)
    print("INITIALIZING DATABASE")
    print("=" * 70)
    
    # Test connection first
    print("\n[1/3] Testing database connection...")
    if not test_connection():
        print("❌ Cannot connect to database. Check your DATABASE_URL")
        sys.exit(1)
    
    # Create tables
    print("\n[2/3] Creating tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Tables created successfully!")
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        sys.exit(1)
    
    # Verify tables
    print("\n[3/3] Verifying tables...")
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    print(f"\nCreated {len(tables)} tables:")
    for table in tables:
        print(f"  ✓ {table}")
    
    print("\n" + "=" * 70)
    print("✅ DATABASE INITIALIZATION COMPLETE!")
    print("=" * 70)


if __name__ == "__main__":
    init_database()