"""
Transaction CRUD Operations
Create, Read, Update, Delete operations for invoice transactions
"""

from src.database.models import InvoiceTransaction  # ← Changed!
from sqlalchemy.orm import Session
from datetime import datetime


class TransactionCRUD:
    """CRUD operations for InvoiceTransaction table"""
    
    @staticmethod
    def create(db: Session, transaction_data: dict):
        """
        Create new invoice transaction
        
        Args:
            db: Database session
            transaction_data: Dictionary with transaction fields
            
        Returns:
            Created InvoiceTransaction object
        """
        transaction = InvoiceTransaction(**transaction_data)  # ← Changed!
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return transaction
    
    @staticmethod
    def get_by_id(db: Session, transaction_id: int):
        """Get transaction by ID"""
        return db.query(InvoiceTransaction).filter(  # ← Changed!
            InvoiceTransaction.id == transaction_id
        ).first()
    
    @staticmethod
    def get_by_transaction_number(db: Session, number: str):
        """Get transaction by transaction number"""
        return db.query(InvoiceTransaction).filter(  # ← Changed!
            InvoiceTransaction.transaction_number == number
        ).first()
    
    @staticmethod
    def get_all(db: Session, skip: int = 0, limit: int = 100):
        """
        Get all transactions with pagination
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of InvoiceTransaction objects
        """
        return db.query(InvoiceTransaction).offset(skip).limit(limit).all()  # ← Changed!
    
    @staticmethod
    def get_by_type(db: Session, doc_type: str):
        """
        Get transactions by type (AP/AR)
        
        Args:
            db: Database session
            doc_type: 'AP' or 'AR'
            
        Returns:
            List of InvoiceTransaction objects
        """
        return db.query(InvoiceTransaction).filter(  # ← Changed!
            InvoiceTransaction.type == doc_type
        ).all()
    
    @staticmethod
    def get_by_date_range(db: Session, start_date, end_date):
        """Get transactions within date range"""
        return db.query(InvoiceTransaction).filter(  # ← Changed!
            InvoiceTransaction.transaction_date >= start_date,
            InvoiceTransaction.transaction_date <= end_date
        ).all()
    
    @staticmethod
    def get_pending_review(db: Session):
        """Get transactions requiring review"""
        return db.query(InvoiceTransaction).filter(  # ← Changed!
            InvoiceTransaction.requires_review == True
        ).all()
    
    @staticmethod
    def get_by_vendor(db: Session, vendor_name: str):
        """Get transactions by vendor name"""
        return db.query(InvoiceTransaction).filter(  # ← Changed!
            InvoiceTransaction.counterparty_name.ilike(f"%{vendor_name}%")
        ).all()
    
    @staticmethod
    def update(db: Session, transaction_id: int, update_data: dict):
        """
        Update transaction
        
        Args:
            db: Database session
            transaction_id: Transaction ID to update
            update_data: Dictionary with fields to update
            
        Returns:
            Updated InvoiceTransaction object
        """
        update_data['updated_at'] = datetime.utcnow()
        
        db.query(InvoiceTransaction).filter(  # ← Changed!
            InvoiceTransaction.id == transaction_id
        ).update(update_data)
        db.commit()
        
        return TransactionCRUD.get_by_id(db, transaction_id)
    
    @staticmethod
    def approve(db: Session, transaction_id: int, approved_by: str):
        """
        Approve a transaction
        
        Args:
            db: Database session
            transaction_id: Transaction ID
            approved_by: Name/ID of approver
            
        Returns:
            Updated InvoiceTransaction object
        """
        update_data = {
            'requires_review': False,
            'processing_status': 'approved',
            'approved_by': approved_by,
            'approved_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        
        db.query(InvoiceTransaction).filter(  # ← Changed!
            InvoiceTransaction.id == transaction_id
        ).update(update_data)
        db.commit()
        
        return TransactionCRUD.get_by_id(db, transaction_id)
    
    @staticmethod
    def delete(db: Session, transaction_id: int):
        """
        Delete transaction
        
        Args:
            db: Database session
            transaction_id: Transaction ID to delete
            
        Returns:
            True if deleted successfully
        """
        transaction = TransactionCRUD.get_by_id(db, transaction_id)
        if transaction:
            db.delete(transaction)
            db.commit()
            return True
        return False
    
    @staticmethod
    def get_statistics(db: Session):
        """
        Get transaction statistics
        
        Returns:
            Dictionary with statistics
        """
        from sqlalchemy import func
        
        total_count = db.query(InvoiceTransaction).count()  # ← Changed!
        ap_count = db.query(InvoiceTransaction).filter(InvoiceTransaction.type == 'AP').count()  # ← Changed!
        ar_count = db.query(InvoiceTransaction).filter(InvoiceTransaction.type == 'AR').count()  # ← Changed!
        pending_count = db.query(InvoiceTransaction).filter(InvoiceTransaction.requires_review == True).count()  # ← Changed!
        
        total_ap_amount = db.query(func.sum(InvoiceTransaction.total_amount)).filter(  # ← Changed!
            InvoiceTransaction.type == 'AP'
        ).scalar() or 0
        
        total_ar_amount = db.query(func.sum(InvoiceTransaction.total_amount)).filter(  # ← Changed!
            InvoiceTransaction.type == 'AR'
        ).scalar() or 0
        
        return {
            'total_transactions': total_count,
            'ap_count': ap_count,
            'ar_count': ar_count,
            'pending_review': pending_count,
            'total_ap_amount': float(total_ap_amount),
            'total_ar_amount': float(total_ar_amount)
        }


# Test functions
if __name__ == "__main__":
    from src.database.connection import SessionLocal
    
    print("Testing Invoice Transaction CRUD...")
    db = SessionLocal()
    
    # Test: Create a transaction
    test_data = {
        'transaction_number': 'TEST-001',
        'transaction_date': datetime.now().date(),
        'description': 'Test transaction',
        'category': 'Office Expenses',
        'account_code': '5100',
        'type': 'AP',
        'total_amount': 100.00,
        'currency': 'SGD',
        'counterparty_name': 'Test Vendor',
        'processing_status': 'completed',
        'confidence_score': 0.95,
        'requires_review': False
    }
    
    try:
        # Create
        transaction = TransactionCRUD.create(db, test_data)
        print(f"✅ Created: {transaction}")
        
        # Read
        retrieved = TransactionCRUD.get_by_id(db, transaction.id)
        print(f"✅ Retrieved: {retrieved}")
        
        # Update
        updated = TransactionCRUD.update(db, transaction.id, {'description': 'Updated description'})
        print(f"✅ Updated: {updated.description}")
        
        # Statistics
        stats = TransactionCRUD.get_statistics(db)
        print(f"✅ Statistics: {stats}")
        
        # Delete
        TransactionCRUD.delete(db, transaction.id)
        print(f"✅ Deleted transaction")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        db.close()