"""
Category CRUD Operations
Create, Read, Update, Delete operations for categories
"""

from src.database.models import Category
from sqlalchemy.orm import Session


class CategoryCRUD:
    """CRUD operations for Category table"""
    
    @staticmethod
    def create(db: Session, category_data: dict):
        """Create new category"""
        category = Category(**category_data)
        db.add(category)
        db.commit()
        db.refresh(category)
        return category
    
    @staticmethod
    def get_by_id(db: Session, category_id: int):
        """Get category by ID"""
        return db.query(Category).filter(
            Category.id == category_id
        ).first()
    
    @staticmethod
    def get_by_name(db: Session, name: str):
        """Get category by name"""
        return db.query(Category).filter(
            Category.name == name
        ).first()
    
    @staticmethod
    def get_by_account_code(db: Session, account_code: str):
        """Get category by account code"""
        return db.query(Category).filter(
            Category.account_code == account_code
        ).first()
    
    @staticmethod
    def get_all(db: Session):
        """Get all categories"""
        return db.query(Category).order_by(Category.account_code).all()
    
    @staticmethod
    def get_by_type(db: Session, category_type: str):
        """
        Get categories by type
        
        Args:
            category_type: 'expense', 'revenue', 'asset', 'liability'
        """
        return db.query(Category).filter(
            Category.type == category_type
        ).order_by(Category.account_code).all()
    
    @staticmethod
    def update(db: Session, category_id: int, update_data: dict):
        """Update category"""
        db.query(Category).filter(
            Category.id == category_id
        ).update(update_data)
        db.commit()
        return CategoryCRUD.get_by_id(db, category_id)
    
    @staticmethod
    def delete(db: Session, category_id: int):
        """Delete category"""
        category = CategoryCRUD.get_by_id(db, category_id)
        if category:
            db.delete(category)
            db.commit()
            return True
        return False


# Test
if __name__ == "__main__":
    from src.database.connection import SessionLocal
    
    print("Testing Category CRUD...")
    db = SessionLocal()
    
    try:
        # Create test category
        test_cat = {
            'name': 'Test Category',
            'account_code': '9999',
            'type': 'expense',
            'description': 'Test category for CRUD operations'
        }
        
        category = CategoryCRUD.create(db, test_cat)
        print(f"✅ Created: {category}")
        
        # Get all categories
        all_cats = CategoryCRUD.get_all(db)
        print(f"✅ Total categories: {len(all_cats)}")
        
        # Delete test category
        CategoryCRUD.delete(db, category.id)
        print(f"✅ Deleted test category")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        db.close()