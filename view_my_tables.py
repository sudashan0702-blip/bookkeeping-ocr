"""
View YOUR tables in the shared database (invoice_transactions, counterparties, categories)
This won't touch your friend's tables!
"""
from src.database.connection import SessionLocal
from src.database.models import InvoiceTransaction, Counterparty, Category
from sqlalchemy import text

def view_my_invoice_transactions():
    """View data from YOUR invoice_transactions table"""
    db = SessionLocal()
    
    try:
        print("=" * 100)
        print("🧾 YOUR INVOICE TRANSACTIONS (invoice_transactions table)")
        print("=" * 100)
        
        transactions = db.query(InvoiceTransaction).order_by(InvoiceTransaction.id.desc()).all()
        
        if not transactions:
            print("📭 No invoice transactions found yet.")
            print("   Run the document processor to add data!")
        else:
            for t in transactions:
                print(f"\n{'='*100}")
                print(f"🆔 Transaction ID: {t.id}")
                print(f"📄 Number: {t.transaction_number}")
                print(f"📊 Type: {t.type} ({'Accounts Receivable' if t.type == 'AR' else 'Accounts Payable'})")
                print(f"📅 Date: {t.transaction_date}")
                print(f"📅 Due Date: {t.due_date}")
                print(f"🏢 Counterparty: {t.counterparty_name}")
                print(f"💰 Amount: ${t.total_amount:.2f} {t.currency}")
                print(f"📂 Category: {t.category_name} ({t.account_code})")
                print(f"✅ Status: {t.status}")
                print(f"🎯 OCR Confidence: {t.ocr_confidence}%")
                print(f"🎯 Extraction Confidence: {t.extraction_confidence}%")
                
                if t.line_items:
                    print(f"\n📋 Line Items:")
                    import json
                    items = json.loads(t.line_items) if isinstance(t.line_items, str) else t.line_items
                    for item in items:
                        desc = item.get('description', 'N/A')
                        amount = item.get('amount', 0)
                        print(f"   • {desc}: ${amount:.2f}")
                
                if t.notes:
                    print(f"\n📝 Notes: {t.notes}")
                
                print(f"🕒 Created: {t.created_at}")
            
            print(f"\n{'='*100}")
            print(f"📊 Total Transactions: {len(transactions)}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

def view_my_counterparties():
    """View YOUR counterparties"""
    db = SessionLocal()
    
    try:
        print("\n" + "=" * 100)
        print("👥 YOUR COUNTERPARTIES (counterparties table)")
        print("=" * 100)
        
        counterparties = db.query(Counterparty).all()
        
        if not counterparties:
            print("📭 No counterparties found.")
        else:
            for c in counterparties:
                print(f"\n🏢 {c.name}")
                print(f"   Type: {c.type}")
                print(f"   Country: {c.country or 'N/A'}")
                print(f"   Tax ID: {c.tax_id or 'N/A'}")
                print(f"   Default Category: {c.default_category or 'N/A'} ({c.default_account_code or 'N/A'})")
                
                # Count transactions
                transaction_count = db.query(InvoiceTransaction).filter(
                    InvoiceTransaction.counterparty_name == c.name
                ).count()
                print(f"   Transactions: {transaction_count}")
            
            print(f"\n📊 Total Counterparties: {len(counterparties)}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        db.close()

def view_my_categories():
    """View YOUR categories"""
    db = SessionLocal()
    
    try:
        print("\n" + "=" * 100)
        print("📂 YOUR CATEGORIES (categories table)")
        print("=" * 100)
        
        categories = db.query(Category).order_by(Category.account_code).all()
        
        if not categories:
            print("📭 No categories found.")
        else:
            # Group by type
            revenue = [c for c in categories if c.type == 'revenue']
            expense = [c for c in categories if c.type == 'expense']
            
            if revenue:
                print("\n💰 REVENUE Categories:")
                for c in revenue:
                    print(f"   {c.account_code} - {c.name}")
            
            if expense:
                print("\n💸 EXPENSE Categories:")
                for c in expense:
                    print(f"   {c.account_code} - {c.name}")
            
            print(f"\n📊 Total Categories: {len(categories)} ({len(revenue)} revenue, {len(expense)} expense)")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        db.close()

def view_summary():
    """Show summary statistics"""
    db = SessionLocal()
    
    try:
        print("\n" + "=" * 100)
        print("📈 SUMMARY STATISTICS")
        print("=" * 100)
        
        # Count everything
        transaction_count = db.query(InvoiceTransaction).count()
        counterparty_count = db.query(Counterparty).count()
        category_count = db.query(Category).count()
        
        print(f"\n📊 Your Data:")
        print(f"   Invoice Transactions: {transaction_count}")
        print(f"   Counterparties: {counterparty_count}")
        print(f"   Categories: {category_count}")
        
        if transaction_count > 0:
            # AR/AP breakdown
            ar_count = db.query(InvoiceTransaction).filter(InvoiceTransaction.type == 'AR').count()
            ap_count = db.query(InvoiceTransaction).filter(InvoiceTransaction.type == 'AP').count()
            
            # Sum totals
            ar_total = db.query(text("SUM(total_amount)")).select_from(InvoiceTransaction).filter(
                InvoiceTransaction.type == 'AR'
            ).scalar() or 0
            
            ap_total = db.query(text("SUM(total_amount)")).select_from(InvoiceTransaction).filter(
                InvoiceTransaction.type == 'AP'
            ).scalar() or 0
            
            print(f"\n💰 Financial Summary:")
            print(f"   AR (Revenue): {ar_count} transactions, ${ar_total:.2f}")
            print(f"   AP (Expenses): {ap_count} transactions, ${ap_total:.2f}")
            print(f"   Net: ${ar_total - ap_total:.2f}")
        
        print("=" * 100)
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    print("\n🔍 Viewing YOUR tables in shared database (192.168.100.161)")
    print("   (This won't show your friend's orders/users/products tables)\n")
    
    view_my_invoice_transactions()
    view_my_counterparties()
    view_my_categories()
    view_summary()
    
    print("\n✅ Done!\n")