"""
Counterparty CRUD Operations
Create, Read, Update, Delete operations for vendors and customers
"""

from src.database.models import Counterparty
from sqlalchemy.orm import Session


class CounterpartyCRUD:
    """CRUD operations for Counterparty table"""
    
    @staticmethod
    def create(db: Session, counterparty_data: dict):
        """Create new counterparty"""
        counterparty = Counterparty(**counterparty_data)
        db.add(counterparty)
        db.commit()
        db.refresh(counterparty)
        return counterparty
    
    @staticmethod
    def get_by_id(db: Session, counterparty_id: int):
        """Get counterparty by ID"""
        return db.query(Counterparty).filter(
            Counterparty.id == counterparty_id
        ).first()
    
    @staticmethod
    def get_by_name(db: Session, name: str):
        """Get counterparty by exact name"""
        return db.query(Counterparty).filter(
            Counterparty.name == name
        ).first()
    
    @staticmethod
    def search_by_name(db: Session, name: str):
        """Search counterparties by name (partial match)"""
        return db.query(Counterparty).filter(
            Counterparty.name.ilike(f"%{name}%")
        ).all()
    
    @staticmethod
    def get_all(db: Session, skip: int = 0, limit: int = 100):
        """Get all counterparties with pagination"""
        return db.query(Counterparty).offset(skip).limit(limit).all()
    
    @staticmethod
    def get_by_type(db: Session, counterparty_type: str):
        """
        Get counterparties by type
        
        Args:
            counterparty_type: 'vendor', 'customer', or 'both'
        """
        return db.query(Counterparty).filter(
            Counterparty.type == counterparty_type
        ).all()
    
    @staticmethod
    def get_by_country(db: Session, country: str):
        """Get counterparties by country code (SG, MY, etc.)"""
        return db.query(Counterparty).filter(
            Counterparty.country == country
        ).all()
    
    @staticmethod
    def update(db: Session, counterparty_id: int, update_data: dict):
        """Update counterparty"""
        from datetime import datetime
        update_data['updated_at'] = datetime.utcnow()
        
        db.query(Counterparty).filter(
            Counterparty.id == counterparty_id
        ).update(update_data)
        db.commit()
        return CounterpartyCRUD.get_by_id(db, counterparty_id)
    
    @staticmethod
    def delete(db: Session, counterparty_id: int):
        """Delete counterparty"""
        counterparty = CounterpartyCRUD.get_by_id(db, counterparty_id)
        if counterparty:
            db.delete(counterparty)
            db.commit()
            return True
        return False
    
    @staticmethod
    def get_or_create(db: Session, name: str, counterparty_type: str = 'vendor', **kwargs):
        """
        Get existing counterparty or create new one
        
        Args:
            db: Database session
            name: Counterparty name
            counterparty_type: 'vendor', 'customer', or 'both'
            **kwargs: Additional fields (tax_id, address, etc.)
            
        Returns:
            Tuple of (Counterparty object, created: bool)
        """
        existing = CounterpartyCRUD.get_by_name(db, name)
        
        if existing:
            return existing, False
        
        # Create new
        counterparty_data = {
            'name': name,
            'type': counterparty_type,
            **kwargs
        }
        
        new_counterparty = CounterpartyCRUD.create(db, counterparty_data)
        return new_counterparty, True


# Test
if __name__ == "__main__":
    from src.database.connection import SessionLocal
    
    print("Testing Counterparty CRUD...")
    db = SessionLocal()
    
    try:
        # Create test vendor
        test_vendor = {
            'name': 'Test Vendor Ltd',
            'type': 'vendor',
            'country': 'SG',
            'default_category': 'Office Expenses',
            'default_account_code': '5100'
        }
        
        vendor = CounterpartyCRUD.create(db, test_vendor)
        print(f"✅ Created: {vendor}")
        
        # Search by name
        results = CounterpartyCRUD.search_by_name(db, 'Test')
        print(f"✅ Search results: {len(results)}")
        
        # Get or create (should return existing)
        existing, created = CounterpartyCRUD.get_or_create(db, 'Test Vendor Ltd', 'vendor')
        print(f"✅ Get or create: {'Created new' if created else 'Found existing'}")
        
        # Delete test vendor
        CounterpartyCRUD.delete(db, vendor.id)
        print(f"✅ Deleted test vendor")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        db.close()