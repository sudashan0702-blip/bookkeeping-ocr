"""Inspect PostgreSQL database schema"""
from sqlalchemy import inspect, create_engine
import os
from dotenv import load_dotenv

load_dotenv()
database_url = os.getenv('DATABASE_URL')

engine = create_engine(database_url)
inspector = inspect(engine)

print("\n" + "="*70)
print("DATABASE SCHEMA INSPECTION")
print("="*70)

# Get all tables
tables = inspector.get_table_names()
print(f"\nTables found: {len(tables)}")
print(f"{tables}\n")

# Inspect each table
for table_name in tables:
    print(f"\n{'─'*70}")
    print(f"TABLE: {table_name}")
    print(f"{'─'*70}")
    
    columns = inspector.get_columns(table_name)
    print(f"Columns ({len(columns)}):")
    for col in columns:
        print(f"  • {col['name']:30s} {str(col['type']):20s} nullable={col['nullable']}")