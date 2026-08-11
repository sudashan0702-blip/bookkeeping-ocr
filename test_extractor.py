from src.ocr.ocr_manager import OCRManager
from src.extractors.master_extractor import MasterExtractor

# Get OCR text
ocr = OCRManager()
ocr_result = ocr.extract_text("data/sample_documents/test_invoice.png")
ocr_items = ocr_result[0]
full_text = '\n'.join([item.get('text', '') for item in ocr_items if isinstance(item, dict) and item.get('text')])

# Extract
extractor = MasterExtractor()
extracted = extractor.extract_all(full_text)

print(f"Type: {type(extracted)}")
print(f"Keys: {extracted.keys() if isinstance(extracted, dict) else 'N/A'}")
print(f"\nContent:")
for key, value in extracted.items():
    if isinstance(value, str):
        print(f"  {key}: {value[:100]}")
    else:
        print(f"  {key}: {value}")