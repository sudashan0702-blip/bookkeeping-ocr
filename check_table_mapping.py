"""
Check which table each model is mapped to
"""
from src.database.models import InvoiceTransaction, Counterparty, Category
from sqlalchemy import inspect

def check_table_names():
    """Show which database table each model uses"""
    
    models = {
        'InvoiceTransaction': InvoiceTransaction,
        'Counterparty': Counterparty,
        'Category': Category
    }
    
    print("=" * 80)
    print("📋 MODEL → TABLE MAPPING")
    print("=" * 80)
    
    for model_name, model_class in models.items():
        table_name = model_class.__tablename__
        print(f"\n{model_name} class")
        print(f"  → Database table: '{table_name}'")
        
        # Show some columns
        mapper = inspect(model_class)
        columns = [col.key for col in mapper.columns]
        print(f"  → Columns ({len(columns)}): {', '.join(columns[:5])}...")
    
    print("\n" + "=" * 80)
    print("\n✅ YOUR tables (should exist):")
    print("   - invoice_transactions")
    print("   - counterparties") 
    print("   - categories")
    
    print("\n⚠️  FRIEND's tables (don't touch!):")
    print("   - transactions (payment transactions)")
    print("   - orders")
    print("   - users")
    print("   - products")
    print("   - etc...")
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    check_table_names()