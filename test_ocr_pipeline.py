"""
Complete OCR Pipeline Test
Tests preprocessing + PaddleOCR integration
"""
from src.ocr.preprocessor import ImagePreprocessor
from src.ocr.paddle_engine import PaddleOCREngine
import os


def test_complete_pipeline():
    """Test preprocessing + OCR together"""
    print("\n" + "=" * 60)
    print("COMPLETE OCR PIPELINE TEST")
    print("=" * 60 + "\n")
    
    # Check for test image
    test_image = 'data/sample_documents/test_invoice.png'
    
    if not os.path.exists(test_image):
        print("❌ No test image found!")
        print("   Run: python create_test_invoice.py first")
        return
    
    try:
        # Step 1: Preprocess image
        print("Step 1: Preprocessing image...")
        preprocessor = ImagePreprocessor()
        original, processed = preprocessor.preprocess(
            test_image,
            denoise_method='bilateral',
            threshold_method='adaptive',
            apply_deskew=True
        )
        print("✅ Preprocessing complete\n")
        
        # Step 2: Initialize OCR engine
        print("Step 2: Initializing OCR engine...")
        ocr_engine = PaddleOCREngine(lang='en')
        print("✅ OCR engine ready\n")
        
        # Step 3: Extract text from ORIGINAL image
        print("Step 3: Extracting text from ORIGINAL image...")
        results_original = ocr_engine.extract_text(test_image)
        avg_conf_original = ocr_engine.get_average_confidence(results_original)
        print(f"✅ Original: {len(results_original)} lines, "
              f"avg confidence: {avg_conf_original:.2%}\n")
        
        # Step 4: Extract text from PREPROCESSED image
        print("Step 4: Extracting text from PREPROCESSED image...")
        results_processed = ocr_engine.extract_text_from_array(processed)
        avg_conf_processed = ocr_engine.get_average_confidence(results_processed)
        print(f"✅ Preprocessed: {len(results_processed)} lines, "
              f"avg confidence: {avg_conf_processed:.2%}\n")
        
        # Step 5: Compare results
        print("=" * 60)
        print("COMPARISON RESULTS")
        print("=" * 60)
        print(f"\nOriginal Image:")
        print(f"  Lines detected: {len(results_original)}")
        print(f"  Average confidence: {avg_conf_original:.2%}")
        
        print(f"\nPreprocessed Image:")
        print(f"  Lines detected: {len(results_processed)}")
        print(f"  Average confidence: {avg_conf_processed:.2%}")
        
        # Determine which is better
        if avg_conf_processed > avg_conf_original:
            improvement = avg_conf_processed - avg_conf_original
            print(f"\n✅ Preprocessing IMPROVED confidence by {improvement:.2%}")
        else:
            print(f"\n⚠️  Preprocessing did not improve confidence")
            print(f"   (This is OK for high-quality images)")
        
        # Display extracted text
        print("\n" + "=" * 60)
        print("EXTRACTED TEXT (from original)")
        print("=" * 60)
        for i, item in enumerate(results_original, 1):
            print(f"{i:2d}. {item['text']}")
        
        print("\n" + "=" * 60)
        print("✅ PIPELINE TEST COMPLETE!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Pipeline test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_complete_pipeline()