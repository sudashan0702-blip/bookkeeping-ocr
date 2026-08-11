"""
Database Models
SQLAlchemy ORM models for bookkeeping system
"""

from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class InvoiceTransaction(Base):
    """Invoice Transaction table - stores all processed invoices (separate from payment transactions)"""
    __tablename__ = 'invoice_transactions'  # ← Changed table name!
    
    # Primary Key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Transaction Details
    transaction_number = Column(String(100), unique=True, nullable=False)
    transaction_date = Column(Date, nullable=False)
    description = Column(Text)
    
    # Classification
    category = Column(String(100), nullable=False)
    account_code = Column(String(20))
    type = Column(String(2), nullable=False)  # AP or AR
    
    # Amounts
    amount = Column(Float)
    tax_amount = Column(Float)
    tax_rate = Column(Float)
    total_amount = Column(Float, nullable=False)
    currency = Column(String(3), default='SGD')
    
    # Counterparty
    counterparty_name = Column(String(255), nullable=False)
    counterparty_tax_id = Column(String(50))
    counterparty_address = Column(Text)
    
    # Document Reference
    document_url = Column(Text)
    document_type = Column(String(50))
    original_filename = Column(String(255))
    
    # Processing Metadata
    processing_status = Column(String(20), default='pending')
    confidence_score = Column(Float)
    requires_review = Column(Boolean, default=False)
    ocr_engine = Column(String(20))
    
    # Audit Trail
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    processed_by = Column(String(100))
    approved_by = Column(String(100))
    approved_at = Column(DateTime)
    
    def __repr__(self):
        return f"<InvoiceTransaction {self.transaction_number} - {self.counterparty_name}>"


class Category(Base):
    """Categories table - expense/revenue categories"""
    __tablename__ = 'categories'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    account_code = Column(String(20), nullable=False)
    type = Column(String(20))  # expense, revenue, asset, liability
    description = Column(Text)
    parent_category_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<Category {self.name} - {self.account_code}>"


class Counterparty(Base):
    """Counterparties table - vendors and customers"""
    __tablename__ = 'counterparties'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)
    type = Column(String(20))  # vendor, customer, both
    tax_id = Column(String(50))
    address = Column(Text)
    email = Column(String(255))
    phone = Column(String(50))
    country = Column(String(2))  # SG, MY, etc.
    
    # Default Settings
    default_category = Column(String(100))
    default_account_code = Column(String(20))
    
    # Audit
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Counterparty {self.name}>"


class ProcessingLog(Base):
    """Processing logs table - audit trail for document processing"""
    __tablename__ = 'processing_logs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer)
    document_url = Column(Text)
    status = Column(String(20))  # success, failed, pending
    error_message = Column(Text)
    raw_ocr_text = Column(Text)
    raw_extracted_data = Column(Text)  # JSON string
    processing_time_ms = Column(Integer)
    ocr_engine = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<ProcessingLog {self.id} - {self.status}>"