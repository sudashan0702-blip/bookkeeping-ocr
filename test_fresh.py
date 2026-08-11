"""
Fresh test with forced module reload
"""
import sys
from pathlib import Path

# Clear any cached imports
for key in list(sys.modules.keys()):
    if 'extractors' in key:
        del sys.modules[key]

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

# Now import fresh
from ocr.ocr_manager import OCRManager
from extractors.invoice_number_extractor import InvoiceNumberExtractor
from extractors.date_extractor import DateExtractor
from extractors.amount_extractor import AmountExtractor
from extractors.counterparty_extractor import CounterpartyExtractor

# Run OCR
print("Running OCR...")
ocr_manager = OCRManager()
ocr_result = ocr_manager.process_document('data/sample_documents/test_invoice.png')
ocr_text = ocr_result['text']

print(f"✓ OCR: {ocr_result['confidence']:.1%} confidence\n")

# Extract fields individually
print("Extracting fields...\n")

# Invoice number
inv_ext = InvoiceNumberExtractor()
inv_result = inv_ext.extract(ocr_text)
print(f"Invoice Number: {inv_result.get('invoice_number')} (confidence: {inv_result.get('confidence'):.1%})")

# Dates
date_ext = DateExtractor()
date_result = date_ext.extract(ocr_text)
print(f"Date: {date_result.get('invoice_date')}")
print(f"Due Date: {date_result.get('due_date')}")

# Amounts
amt_ext = AmountExtractor()
amt_result = amt_ext.extract(ocr_text)
print(f"\nSubtotal: {amt_result.get('subtotal')}")
print(f"Tax: {amt_result.get('tax_amount')} ({amt_result.get('tax_rate')}%)")
print(f"Total: {amt_result.get('total_amount')} {amt_result.get('currency')}")
print(f"Valid: {amt_result['validation']['is_valid']}")

# Counterparty
cp_ext = CounterpartyExtractor()
cp_result = cp_ext.extract(ocr_text)
print(f"\nVendor: {cp_result['vendor'].get('name')}")
print(f"Customer: {cp_result['customer'].get('name')}")

print("\n" + "="*70)
print("EXPECTED:")
print("  Invoice: INV-2024-001")
print("  Total: 316.1 SGD")
print("  Customer: XYZ Corporation")
print("="*70)