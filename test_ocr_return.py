from src.ocr.ocr_manager import OCRManager

ocr = OCRManager()
result = ocr.extract_text("data/sample_documents/test_invoice.png")

print(f"Type: {type(result)}")
print(f"Length: {len(result) if isinstance(result, (tuple, list)) else 'N/A'}")

if isinstance(result, tuple):
    print(f"\nTuple with {len(result)} elements:")
    for i, item in enumerate(result):
        print(f"  [{i}] Type: {type(item).__name__}")
        if isinstance(item, str):
            print(f"      Value (first 200 chars): {item[:200]}")
        else:
            print(f"      Value: {item}")
elif isinstance(result, dict):
    print(f"\nDict with keys: {result.keys()}")
    for key in result:
        val = result[key]
        if isinstance(val, str):
            print(f"  {key}: {val[:100]}...")
        else:
            print(f"  {key}: {val}")
else:
    print(f"\nDirect value (first 200 chars):\n{str(result)[:200]}")