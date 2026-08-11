"""
Bookkeeping OCR API
FastAPI service for invoice processing and bookkeeping management
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List, Optional
from datetime import datetime
import os
import shutil
from pydantic import BaseModel, ConfigDict

# Import your existing processors
from src.processors.document_processor import DocumentProcessor
from src.database.transaction_crud import TransactionCRUD
from src.database.connection import SessionLocal

# Initialize FastAPI
app = FastAPI(
    title="Bookkeeping OCR API",
    description="Automated invoice processing and bookkeeping management",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS Configuration - Allow your InvoiceFlow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5000",  # InvoiceFlow local
        "http://localhost:3000",  # React dev server
        "https://*.replit.dev",   # Replit deployments
        "*"  # Allow all for development (restrict in production!)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize document processor
processor = DocumentProcessor()

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================
# PYDANTIC MODELS (Request/Response schemas)
# ============================================

class TransactionResponse(BaseModel):
    """Response model for transaction data"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    filename: str
    document_type: str
    vendor_customer_name: str
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    subtotal: Optional[float] = None
    tax_amount: Optional[float] = None
    tax_rate: Optional[float] = None
    total_amount: float
    currency: str
    category: str
    notes: Optional[str] = None
    requires_review: bool
    confidence_score: float
    created_at: str


class TransactionUpdate(BaseModel):
    """Model for updating transaction fields"""
    vendor_customer_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    subtotal: Optional[float] = None
    tax_amount: Optional[float] = None
    tax_rate: Optional[float] = None
    total_amount: Optional[float] = None
    currency: Optional[str] = None
    category: Optional[str] = None
    notes: Optional[str] = None


class UploadResponse(BaseModel):
    """Response for upload endpoint"""
    status: str
    message: str
    transaction_id: int
    extracted_data: dict
    processing_details: dict


class StatsResponse(BaseModel):
    """Statistics response"""
    total_transactions: int
    ap_count: int
    ar_count: int
    total_ap_amount: float
    total_ar_amount: float
    pending_review: int
    categories_breakdown: dict


# ============================================
# API ENDPOINTS
# ============================================

@app.get("/")
async def root():
    """API root - health check"""
    return {
        "service": "Bookkeeping OCR API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "docs": "/api/docs",
            "upload": "POST /api/bookkeeping/upload",
            "transactions": "GET /api/bookkeeping/transactions",
            "stats": "GET /api/bookkeeping/stats"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/api/bookkeeping/upload", response_model=UploadResponse)
async def upload_invoice(
    file: UploadFile = File(...),
    company_names: Optional[str] = None
):
    """
    Upload and process invoice/receipt
    
    Args:
        file: Invoice file (PDF, JPG, PNG)
        company_names: Optional comma-separated list of your company names for AP/AR classification
    
    Returns:
        Processed transaction data with all extracted fields
    """
    
    # Validate file type
    allowed_types = ['image/jpeg', 'image/png', 'image/jpg', 'application/pdf']
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"File type {file.content_type} not allowed. Allowed: JPG, PNG, PDF"
        )
    
    # Validate file size (max 10MB)
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to start
    
    if file_size > 10 * 1024 * 1024:  # 10MB
        raise HTTPException(
            status_code=400,
            detail="File too large. Maximum size: 10MB"
        )
    
    try:
        # Save uploaded file temporarily
        upload_dir = "data/uploads"
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, file.filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Process document through your OCR pipeline
        company_list = company_names.split(',') if company_names else None
        result = processor.process_document(file_path, company_list)
        
        if result['status'] != 'success':
            raise HTTPException(
                status_code=500,
                detail=f"Processing failed: {result.get('error', 'Unknown error')}"
            )
        
        # Extract transaction data from database
        db = next(get_db())
        transaction = TransactionCRUD.get_by_id(db, result['transaction_id'])
        
        # Format response
        return UploadResponse(
            status="success",
            message="Invoice processed successfully",
            transaction_id=transaction.id,
            extracted_data={
                "id": transaction.id,
                "filename": transaction.original_filename,
                "document_type": transaction.type,
                "vendor_customer_name": transaction.counterparty_name,
                "invoice_number": transaction.transaction_number,
                "invoice_date": str(transaction.transaction_date) if transaction.transaction_date else None,
                "subtotal": float(transaction.amount) if transaction.amount else None,
                "tax_amount": float(transaction.tax_amount) if transaction.tax_amount else None,
                "tax_rate": float(transaction.tax_rate) if transaction.tax_rate else None,
                "total_amount": float(transaction.total_amount),
                "currency": transaction.currency,
                "category": transaction.category,
                "notes": transaction.description
            },
            processing_details={
                "ocr_confidence": result['steps']['ocr']['confidence'] * 100,
                "extraction_confidence": result['steps']['extraction']['confidence'] * 100,
                "classification_confidence": result['steps']['classification']['confidence'] * 100,
                "requires_review": transaction.requires_review,
                "ocr_engine": result['steps']['ocr']['engine']
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing invoice: {str(e)}"
        )


@app.get("/api/bookkeeping/transactions")
async def get_transactions(
    skip: int = 0,
    limit: int = 100,
    type: Optional[str] = None,
    db = Depends(get_db)
):
    """
    Get all bookkeeping transactions
    
    Args:
        skip: Number of records to skip (pagination)
        limit: Maximum records to return
        type: Filter by type ('AP' or 'AR')
    
    Returns:
        List of transactions with all 12 metadata fields
    """
    
    try:
        # Get transactions from database
        if type:
            transactions = TransactionCRUD.get_by_type(db, type)
        else:
            transactions = TransactionCRUD.get_all(db, skip, limit)
        
        # Format response with all required fields
        result = []
        for t in transactions:
            result.append({
                "id": t.id,
                "filename": t.original_filename or "N/A",
                "document_type": t.type,
                "vendor_customer_name": t.counterparty_name,
                "invoice_number": t.transaction_number,
                "invoice_date": str(t.transaction_date) if t.transaction_date else None,
                "subtotal": float(t.amount) if t.amount else None,
                "tax_amount": float(t.tax_amount) if t.tax_amount else None,
                "tax_rate": float(t.tax_rate) if t.tax_rate else None,
                "total_amount": float(t.total_amount) if t.total_amount else 0.0,
                "currency": t.currency or "SGD",
                "category": t.category,
                "notes": t.description,
                "requires_review": t.requires_review,
                "confidence_score": float(t.confidence_score) if t.confidence_score else 0.0,
                "created_at": t.created_at.isoformat() if t.created_at else None
            })
        
        return {
            "total": len(result),
            "transactions": result
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching transactions: {str(e)}"
        )


@app.get("/api/bookkeeping/transaction/{transaction_id}")
async def get_transaction(
    transaction_id: int,
    db = Depends(get_db)
):
    """
    Get single transaction by ID
    
    Args:
        transaction_id: Transaction ID
    
    Returns:
        Complete transaction details
    """
    
    transaction = TransactionCRUD.get_by_id(db, transaction_id)
    
    if not transaction:
        raise HTTPException(
            status_code=404,
            detail=f"Transaction {transaction_id} not found"
        )
    
    return {
        "id": transaction.id,
        "filename": transaction.original_filename,
        "document_type": transaction.type,
        "vendor_customer_name": transaction.counterparty_name,
        "invoice_number": transaction.transaction_number,
        "invoice_date": str(transaction.transaction_date) if transaction.transaction_date else None,
        "subtotal": float(transaction.amount) if transaction.amount else None,
        "tax_amount": float(transaction.tax_amount) if transaction.tax_amount else None,
        "tax_rate": float(transaction.tax_rate) if transaction.tax_rate else None,
        "total_amount": float(transaction.total_amount) if transaction.total_amount else 0.0,
        "currency": transaction.currency,
        "category": transaction.category,
        "notes": transaction.description,
        "requires_review": transaction.requires_review,
        "confidence_score": float(transaction.confidence_score) if transaction.confidence_score else 0.0,
        "created_at": transaction.created_at.isoformat() if transaction.created_at else None,
        "updated_at": transaction.updated_at.isoformat() if transaction.updated_at else None
    }


@app.put("/api/bookkeeping/transaction/{transaction_id}")
async def update_transaction(
    transaction_id: int,
    update_data: TransactionUpdate,
    db = Depends(get_db)
):
    """
    Update transaction fields
    
    Args:
        transaction_id: Transaction ID
        update_data: Fields to update
    
    Returns:
        Updated transaction
    """
    
    # Check if transaction exists
    transaction = TransactionCRUD.get_by_id(db, transaction_id)
    if not transaction:
        raise HTTPException(
            status_code=404,
            detail=f"Transaction {transaction_id} not found"
        )
    
    # Prepare update data
    update_dict = update_data.dict(exclude_unset=True)
    
    # Map field names to database columns
    db_update = {}
    if 'vendor_customer_name' in update_dict:
        db_update['counterparty_name'] = update_dict['vendor_customer_name']
    if 'invoice_number' in update_dict:
        db_update['transaction_number'] = update_dict['invoice_number']
    if 'invoice_date' in update_dict:
        db_update['transaction_date'] = update_dict['invoice_date']
    if 'subtotal' in update_dict:
        db_update['amount'] = update_dict['subtotal']
    if 'notes' in update_dict:
        db_update['description'] = update_dict['notes']
    
    # Add other direct mappings
    for field in ['tax_amount', 'tax_rate', 'total_amount', 'currency', 'category']:
        if field in update_dict:
            db_update[field] = update_dict[field]
    
    # Update in database
    updated_transaction = TransactionCRUD.update(db, transaction_id, db_update)
    
    return {
        "status": "success",
        "message": "Transaction updated successfully",
        "transaction_id": updated_transaction.id
    }


@app.delete("/api/bookkeeping/transaction/{transaction_id}")
async def delete_transaction(
    transaction_id: int,
    db = Depends(get_db)
):
    """
    Delete transaction
    
    Args:
        transaction_id: Transaction ID
    
    Returns:
        Deletion confirmation
    """
    
    success = TransactionCRUD.delete(db, transaction_id)
    
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"Transaction {transaction_id} not found"
        )
    
    return {
        "status": "success",
        "message": f"Transaction {transaction_id} deleted successfully"
    }


@app.get("/api/bookkeeping/stats", response_model=StatsResponse)
async def get_statistics(db = Depends(get_db)):
    """
    Get bookkeeping statistics
    
    Returns:
        Statistics including AP/AR totals, categories breakdown
    """
    
    try:
        stats = TransactionCRUD.get_statistics(db)
        
        # Get category breakdown
        from sqlalchemy import func
        from src.database.models import InvoiceTransaction
        
        category_breakdown = db.query(
            InvoiceTransaction.category,
            func.sum(InvoiceTransaction.total_amount).label('total')
        ).group_by(InvoiceTransaction.category).all()
        
        categories = {cat: float(total) for cat, total in category_breakdown}
        
        return StatsResponse(
            total_transactions=stats['total_transactions'],
            ap_count=stats['ap_count'],
            ar_count=stats['ar_count'],
            total_ap_amount=stats['total_ap_amount'],
            total_ar_amount=stats['total_ar_amount'],
            pending_review=stats['pending_review'],
            categories_breakdown=categories
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching statistics: {str(e)}"
        )


# ============================================
# RUN SERVER
# ============================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )