"""
Clear test data from database
Run this to delete the duplicate invoice before testing again
"""
from src.database.connection import SessionLocal
from src.database.models import InvoiceTransaction, Counterparty

def clear_test_data():
    """Delete test invoice INV-2024-001 and related data"""
    db = SessionLocal()
    try:
        # Delete the invoice transaction
        deleted_transactions = db.query(InvoiceTransaction).filter(
            InvoiceTransaction.transaction_number == 'INV-2024-001'
        ).delete()
        
        print(f"✅ Deleted {deleted_transactions} transaction(s) with number INV-2024-001")
        
        # Optional: Delete test counterparty (only if you want)
        # Check if XYZ Corporation has any other transactions
        other_transactions = db.query(InvoiceTransaction).filter(
            InvoiceTransaction.counterparty_name == 'XYZ Corporation'
        ).count()
        
        if other_transactions == 0:
            # Safe to delete the counterparty
            deleted_counterparty = db.query(Counterparty).filter(
                Counterparty.name == 'XYZ Corporation'
            ).delete()
            
            if deleted_counterparty > 0:
                print(f"✅ Deleted counterparty: XYZ Corporation")
        else:
            print(f"ℹ️  Kept counterparty 'XYZ Corporation' ({other_transactions} other transactions)")
        
        db.commit()
        print("\n🎉 Database cleaned! You can now test the pipeline again!")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    print("🗑️  Clearing test data...")
    clear_test_data()