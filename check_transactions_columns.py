"""Check actual transactions table columns in PostgreSQL"""
from src.database.connection import engine
from sqlalchemy import inspect

try:
    inspector = inspect(engine)
    columns = inspector.get_columns('transactions')
    
    print("\n" + "="*70)
    print("ACTUAL TRANSACTIONS TABLE COLUMNS IN PostgreSQL")
    print("="*70 + "\n")
    
    if not columns:
        print("❌ No columns found (table might not exist or be empty)")
    else:
        for col in columns:
            print(f"  • {col['name']:30s} {str(col['type']):20s} nullable={col['nullable']}")
    
    print("\n" + "="*70)
    
except Exception as e:
    print(f"❌ Error: {e}")