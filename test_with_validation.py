"""
Test Complete Pipeline: OCR → Extraction → Validation
Run with: python test_with_validation.py --image path/to/invoice.png
"""

import sys
import os
import argparse
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ocr.ocr_manager import OCRManager
from extractors.master_extractor import MasterExtractor
from validators.data_validator import DataValidator


def test_full_pipeline(image_path):
    """Test: OCR → Extraction → Validation"""
    
    print("\n" + "="*70)
    print("COMPLETE INVOICE PROCESSING PIPELINE")
    print("="*70)
    
    image_path = Path(image_path)
    
    if not image_path.exists():
        print(f"❌ Error: Image not found: {image_path}")
        return
    
    print(f"\nProcessing: {image_path.name}")
    
    # STEP 1: OCR
    print("\n[STEP 1/3] Running OCR...")
    ocr_manager = OCRManager()
    
    try:
        ocr_results, ocr_metadata = ocr_manager.extract_text(str(image_path), strategy='best')
        ocr_text = ocr_manager.get_combined_text(ocr_results)
        ocr_confidence = ocr_metadata.get('confidence', 0)
        
        print(f"✓ OCR Complete: {ocr_confidence:.1%} confidence, {len(ocr_text)} chars")
    except Exception as e:
        print(f"❌ OCR Failed: {e}")
        return
    
    # STEP 2: Field Extraction
    print("\n[STEP 2/3] Extracting fields...")
    extractor = MasterExtractor()
    
    try:
        extracted_data = extractor.extract_all(ocr_text)
        extraction_status = extracted_data.get('extraction_status', 'UNKNOWN')
        extraction_confidence = extracted_data.get('overall_confidence', 0)
        
        print(f"✓ Extraction Complete: {extraction_confidence:.1%} confidence, status: {extraction_status}")
    except Exception as e:
        print(f"❌ Extraction Failed: {e}")
        return
    
    # STEP 3: Data Validation
    print("\n[STEP 3/3] Validating data...")
    validator = DataValidator()
    
    try:
        validation_result = validator.validate(extracted_data)
        is_valid = validation_result['is_valid']
        
        print(f"✓ Validation Complete: {validation_result['validation_summary']}")
    except Exception as e:
        print(f"❌ Validation Failed: {e}")
        return
    
    # Save results
    output_dir = Path('data/processed')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Save extracted + validated data
    output_file = output_dir / f"{image_path.stem}_validated.json"
    complete_result = {
        'ocr_metadata': {
            'engine': ocr_metadata.get('selected_engine'),
            'confidence': ocr_confidence,
            'text_length': len(ocr_text)
        },
        'extracted_data': extracted_data,
        'validation': validation_result
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(complete_result, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Saved results: {output_file}")
    
    # Display Results
    print("\n" + "="*70)
    print("PIPELINE RESULTS")
    print("="*70)
    
    # OCR Info
    print(f"\n🔍 OCR: {ocr_confidence:.1%} confidence ({ocr_metadata.get('selected_engine')})")
    
    # Extraction Info
    print(f"\n📊 EXTRACTION: {extraction_confidence:.1%} confidence")
    print(f"   Status: {extraction_status}")
    
    print(f"\n📋 Invoice: {extracted_data.get('transaction_number', 'N/A')}")
    print(f"   Date: {extracted_data.get('date', 'N/A')}")
    print(f"   Amount: ${extracted_data.get('total_amount', 0):.2f} {extracted_data.get('currency', '')}")
    print(f"   Vendor: {extracted_data.get('vendor_name', 'N/A')}")
    
    # Validation Results
    if is_valid:
        print(f"\n✅ VALIDATION: PASSED")
    else:
        print(f"\n❌ VALIDATION: FAILED")
    
    if validation_result['errors']:
        print(f"\n❌ Errors ({len(validation_result['errors'])}):")
        for error in validation_result['errors']:
            print(f"   • {error}")
    
    if validation_result['warnings']:
        print(f"\n⚠️  Warnings ({len(validation_result['warnings'])}):")
        for warning in validation_result['warnings']:
            print(f"   • {warning}")
    
    if validation_result['info']:
        print(f"\nℹ️  Info ({len(validation_result['info'])}):")
        for info in validation_result['info']:
            print(f"   • {info}")
    
    # Overall Status
    print("\n" + "="*70)
    print("OVERALL STATUS")
    print("="*70)
    
    status_icon = "✅" if is_valid else "❌"
    print(f"\n{status_icon} OCR: {ocr_confidence:.1%}")
    print(f"{status_icon} Extraction: {extraction_confidence:.1%}")
    print(f"{'✅' if is_valid else '❌'} Validation: {'PASS' if is_valid else 'FAIL'}")
    
    if is_valid and extraction_confidence > 0.9:
        print(f"\n🎉 Invoice ready for bookkeeping!")
    elif is_valid:
        print(f"\n⚠️  Invoice valid but extraction confidence could be higher")
    else:
        print(f"\n❌ Invoice needs review before processing")
    
    print("="*70)
    
    return complete_result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Test Full Pipeline with Validation')
    parser.add_argument('--image', type=str, required=True, help='Path to invoice image')
    
    args = parser.parse_args()
    
    test_full_pipeline(args.image)