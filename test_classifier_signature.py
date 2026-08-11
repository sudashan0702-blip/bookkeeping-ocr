from src.processors.ap_ar_classifier import APARClassifier
import inspect

classifier = APARClassifier()

# Check signature
sig = inspect.signature(classifier.classify)
print(f"Signature: {sig}")
print(f"Parameters: {list(sig.parameters.keys())}")

# Try calling with just extracted data
from src.ocr.ocr_manager import OCRManager
from src.extractors.master_extractor import MasterExtractor

ocr = OCRManager()
ocr_result = ocr.extract_text("data/sample_documents/test_invoice.png")
ocr_items = ocr_result[0]
full_text = '\n'.join([item.get('text', '') for item in ocr_items if isinstance(item, dict) and item.get('text')])

extractor = MasterExtractor()
extracted = extractor.extract_all(full_text)

# Try the classify method
try:
    result = classifier.classify(extracted)
    print(f"\nSuccess with 1 arg! Result: {result}")
except Exception as e:
    print(f"\nFailed with 1 arg: {e}")
    
try:
    result = classifier.classify(extracted, ["ABC Company"])
    print(f"\nSuccess with 2 args! Result: {result}")
except Exception as e:
    print(f"\nFailed with 2 args: {e}")