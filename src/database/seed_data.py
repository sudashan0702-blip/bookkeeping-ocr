"""
Database Seed Data
Populates initial categories and sample counterparties
"""

from src.database.connection import SessionLocal
from src.database.category_crud import CategoryCRUD
from src.database.counterparty_crud import CounterpartyCRUD


# Singapore Chart of Accounts - Common Categories
CATEGORIES = [
    # Revenue (4000-4999)
    {'name': 'Sales Revenue', 'account_code': '4000', 'type': 'revenue', 'description': 'Product/service sales'},
    {'name': 'Service Income', 'account_code': '4100', 'type': 'revenue', 'description': 'Service-based income'},
    {'name': 'Interest Income', 'account_code': '4200', 'type': 'revenue', 'description': 'Interest earned'},
    {'name': 'Other Income', 'account_code': '4900', 'type': 'revenue', 'description': 'Miscellaneous income'},
    
    # Cost of Goods Sold (5000-5099)
    {'name': 'Cost of Goods Sold', 'account_code': '5000', 'type': 'expense', 'description': 'Direct costs of products sold'},
    {'name': 'Freight & Delivery', 'account_code': '5010', 'type': 'expense', 'description': 'Shipping and delivery costs'},
    
    # Operating Expenses (5100-5999)
    {'name': 'Office Supplies', 'account_code': '5100', 'type': 'expense', 'description': 'Stationery, printing, etc.'},
    {'name': 'Office Rent', 'account_code': '5200', 'type': 'expense', 'description': 'Monthly office rental'},
    {'name': 'Utilities', 'account_code': '5210', 'type': 'expense', 'description': 'Electricity, water, internet'},
    {'name': 'Telephone & Internet', 'account_code': '5220', 'type': 'expense', 'description': 'Phone and internet bills'},
    {'name': 'Insurance', 'account_code': '5300', 'type': 'expense', 'description': 'Business insurance'},
    {'name': 'Professional Fees', 'account_code': '5400', 'type': 'expense', 'description': 'Legal, accounting fees'},
    {'name': 'Marketing & Advertising', 'account_code': '5500', 'type': 'expense', 'description': 'Marketing expenses'},
    {'name': 'Travel & Entertainment', 'account_code': '5600', 'type': 'expense', 'description': 'Business travel, meals'},
    {'name': 'Staff Salary', 'account_code': '5700', 'type': 'expense', 'description': 'Employee salaries'},
    {'name': 'CPF Contributions', 'account_code': '5710', 'type': 'expense', 'description': 'Employer CPF'},
    {'name': 'Training & Development', 'account_code': '5720', 'type': 'expense', 'description': 'Employee training'},
    {'name': 'Software & Subscriptions', 'account_code': '5800', 'type': 'expense', 'description': 'SaaS, software licenses'},
    {'name': 'Bank Charges', 'account_code': '5900', 'type': 'expense', 'description': 'Bank fees and charges'},
    {'name': 'Depreciation', 'account_code': '5950', 'type': 'expense', 'description': 'Asset depreciation'},
    {'name': 'Miscellaneous Expenses', 'account_code': '5999', 'type': 'expense', 'description': 'Other expenses'},
]


# Sample vendors (optional - for testing)
SAMPLE_VENDORS = [
    {
        'name': 'Singapore Power',
        'type': 'vendor',
        'country': 'SG',
        'default_category': 'Utilities',
        'default_account_code': '5210'
    },
    {
        'name': 'Singtel',
        'type': 'vendor',
        'country': 'SG',
        'default_category': 'Telephone & Internet',
        'default_account_code': '5220'
    },
    {
        'name': 'Popular Bookstore',
        'type': 'vendor',
        'country': 'SG',
        'default_category': 'Office Supplies',
        'default_account_code': '5100'
    },
]


def seed_categories(db: SessionLocal):
    """Populate categories table"""
    print("\n📊 Seeding Categories...")
    
    created_count = 0
    skipped_count = 0
    
    for cat_data in CATEGORIES:
        existing = CategoryCRUD.get_by_account_code(db, cat_data['account_code'])
        
        if existing:
            print(f"  ⏭️  Skipping: {cat_data['name']} (already exists)")
            skipped_count += 1
        else:
            category = CategoryCRUD.create(db, cat_data)
            print(f"  ✅ Created: {category.name} ({category.account_code})")
            created_count += 1
    
    print(f"\n📊 Categories Summary:")
    print(f"   ✅ Created: {created_count}")
    print(f"   ⏭️  Skipped: {skipped_count}")
    print(f"   📈 Total: {len(CategoryCRUD.get_all(db))}")


def seed_vendors(db: SessionLocal):
    """Populate sample vendors (optional)"""
    print("\n👥 Seeding Sample Vendors...")
    
    created_count = 0
    skipped_count = 0
    
    for vendor_data in SAMPLE_VENDORS:
        existing = CounterpartyCRUD.get_by_name(db, vendor_data['name'])
        
        if existing:
            print(f"  ⏭️  Skipping: {vendor_data['name']} (already exists)")
            skipped_count += 1
        else:
            vendor = CounterpartyCRUD.create(db, vendor_data)
            print(f"  ✅ Created: {vendor.name}")
            created_count += 1
    
    print(f"\n👥 Vendors Summary:")
    print(f"   ✅ Created: {created_count}")
    print(f"   ⏭️  Skipped: {skipped_count}")
    print(f"   📈 Total: {len(CounterpartyCRUD.get_all(db))}")


def seed_all():
    """Run all seed scripts"""
    print("=" * 70)
    print("🌱 SEEDING DATABASE")
    print("=" * 70)
    
    db = SessionLocal()
    
    try:
        seed_categories(db)
        seed_vendors(db)
        
        print("\n" + "=" * 70)
        print("✅ DATABASE SEEDING COMPLETE!")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Error during seeding: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_all()