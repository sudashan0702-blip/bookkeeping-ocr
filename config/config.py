"""
Configuration module for Bookkeeping OCR System
Loads settings from .env file
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from .env file
load_dotenv()

class Config:
    """Application configuration class"""
    
    # ============================================
    # OCR SETTINGS
    # ============================================
    PRIMARY_OCR = os.getenv('PRIMARY_OCR', 'paddleocr')
    FALLBACK_OCR = os.getenv('FALLBACK_OCR', 'tesseract')
    CONFIDENCE_THRESHOLD = float(os.getenv('CONFIDENCE_THRESHOLD', 0.85))
    
    # Tesseract path (Windows)
    TESSERACT_PATH = os.getenv('TESSERACT_PATH', r'C:\Program Files\Tesseract-OCR\tesseract.exe')
    
    # ============================================
    # DATABASE SETTINGS
    # ============================================
    DB_TYPE = os.getenv('DB_TYPE', 'postgresql')
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('DB_PORT', 5432))
    DB_NAME = os.getenv('DB_NAME', 'bookkeeping_db')
    DB_USER = os.getenv('DB_USER', 'admin')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    
    @staticmethod
    def get_database_url():
        """Build database connection URL"""
        return (f"{Config.DB_TYPE}://{Config.DB_USER}:{Config.DB_PASSWORD}"
                f"@{Config.DB_HOST}:{Config.DB_PORT}/{Config.DB_NAME}")
    
    # ============================================
    # FILE PATHS
    # ============================================
    BASE_DIR = Path(__file__).resolve().parent.parent
    UPLOAD_FOLDER = BASE_DIR / 'data' / 'uploads'
    PROCESSED_FOLDER = BASE_DIR / 'data' / 'processed'
    FAILED_FOLDER = BASE_DIR / 'data' / 'failed'
    LOG_FOLDER = BASE_DIR / 'logs'
    SAMPLE_DOCUMENTS = BASE_DIR / 'data' / 'sample_documents'
    
    # Create folders if they don't exist
    @staticmethod
    def create_folders():
        """Create necessary folders if they don't exist"""
        folders = [
            Config.UPLOAD_FOLDER,
            Config.PROCESSED_FOLDER,
            Config.FAILED_FOLDER,
            Config.LOG_FOLDER,
            Config.SAMPLE_DOCUMENTS,
        ]
        for folder in folders:
            folder.mkdir(parents=True, exist_ok=True)
    
    # ============================================
    # TAX SETTINGS (Singapore & Malaysia)
    # ============================================
    DEFAULT_COUNTRY = os.getenv('DEFAULT_COUNTRY', 'SG')
    SG_TAX_RATE = float(os.getenv('SG_TAX_RATE', 9))
    MY_SST_RATE = float(os.getenv('MY_SST_RATE', 6))
    
    TAX_RATES = {
        'SG': SG_TAX_RATE,
        'MY': MY_SST_RATE,
    }
    
    # ============================================
    # GOOGLE DRIVE SETTINGS (for later)
    # ============================================
    GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID', '')
    GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET', '')
    INBOX_FOLDER_ID = os.getenv('INBOX_FOLDER_ID', '')
    PROCESSING_FOLDER_ID = os.getenv('PROCESSING_FOLDER_ID', '')
    COMPLETED_FOLDER_ID = os.getenv('COMPLETED_FOLDER_ID', '')
    FAILED_FOLDER_ID = os.getenv('FAILED_FOLDER_ID', '')
    
    # ============================================
    # PROCESSING SETTINGS
    # ============================================
    MAX_FILE_SIZE_MB = int(os.getenv('MAX_FILE_SIZE_MB', 10))
    ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png'}
    MIN_IMAGE_DPI = int(os.getenv('MIN_IMAGE_DPI', 300))
    
    # ============================================
    # API SETTINGS
    # ============================================
    API_HOST = os.getenv('API_HOST', '0.0.0.0')
    API_PORT = int(os.getenv('API_PORT', 8000))
    API_DEBUG = os.getenv('API_DEBUG', 'True').lower() == 'true'
    
    # ============================================
    # LOGGING SETTINGS
    # ============================================
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # ============================================
    # VALIDATION SETTINGS
    # ============================================
    AMOUNT_TOLERANCE_PERCENT = float(os.getenv('AMOUNT_TOLERANCE_PERCENT', 1.0))
    MAX_INVOICE_AGE_DAYS = int(os.getenv('MAX_INVOICE_AGE_DAYS', 3650))


# Initialize folders on import
Config.create_folders()


# Quick test when running this file directly
if __name__ == "__main__":
    print("=" * 60)
    print("CONFIGURATION TEST")
    print("=" * 60)
    print(f"\n📁 Paths:")
    print(f"   Base Directory: {Config.BASE_DIR}")
    print(f"   Upload Folder: {Config.UPLOAD_FOLDER}")
    print(f"   Processed Folder: {Config.PROCESSED_FOLDER}")
    print(f"   Failed Folder: {Config.FAILED_FOLDER}")
    print(f"   Log Folder: {Config.LOG_FOLDER}")
    
    print(f"\n🔍 OCR Settings:")
    print(f"   Primary OCR: {Config.PRIMARY_OCR}")
    print(f"   Fallback OCR: {Config.FALLBACK_OCR}")
    print(f"   Confidence Threshold: {Config.CONFIDENCE_THRESHOLD}")
    print(f"   Tesseract Path: {Config.TESSERACT_PATH}")
    
    print(f"\n💰 Tax Settings:")
    print(f"   Default Country: {Config.DEFAULT_COUNTRY}")
    print(f"   Singapore GST: {Config.SG_TAX_RATE}%")
    print(f"   Malaysia SST: {Config.MY_SST_RATE}%")
    
    print(f"\n🗄️  Database:")
    print(f"   Type: {Config.DB_TYPE}")
    print(f"   Host: {Config.DB_HOST}")
    print(f"   Port: {Config.DB_PORT}")
    print(f"   Database: {Config.DB_NAME}")
    print(f"   User: {Config.DB_USER}")
    
    print(f"\n🌐 API Settings:")
    print(f"   Host: {Config.API_HOST}")
    print(f"   Port: {Config.API_PORT}")
    print(f"   Debug: {Config.API_DEBUG}")
    
    print(f"\n⚙️  Processing Settings:")
    print(f"   Max File Size: {Config.MAX_FILE_SIZE_MB} MB")
    print(f"   Min Image DPI: {Config.MIN_IMAGE_DPI}")
    print(f"   Amount Tolerance: {Config.AMOUNT_TOLERANCE_PERCENT}%")
    
    print("\n" + "=" * 60)
    print("✅ Configuration loaded successfully!")
    print("=" * 60)