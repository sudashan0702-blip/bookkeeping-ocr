"""
Complete Pipeline Test: OCR → Extraction → Validation → AP/AR Classification
Run with: python test_complete_pipeline.py --image path/to/invoice.png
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
from processors.ap_ar_classifier import APARClassifier


def test_complete_pipeline(image_path, your_company_names=None):
    """Test: OCR → Extraction → Validation → Classification"""
    
    print("\n" + "="*70)
    print("COMPLETE INVOICE PROCESSING PIPELINE")
    print("OCR → Extraction → Validation → AP/AR Classification")
    print("="*70)
    
    image_path = Path(image_path)
    
    if not image_path.exists():
        print(f"❌ Error: Image not found: {image_path}")
        return
    
    print(f"\nProcessing: {image_path.name}")
    
    # STEP 1: OCR
    print("\n[STEP 1/4] Running OCR...")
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
    print("\n[STEP 2/4] Extracting fields...")
    extractor = MasterExtractor()
    
    try:
        extracted_data = extractor.extract_all(ocr_text)
        extraction_confidence = extracted_data.get('overall_confidence', 0)
        
        print(f"✓ Extraction Complete: {extraction_confidence:.1%} confidence")
    except Exception as e:
        print(f"❌ Extraction Failed: {e}")
        return
    
    # STEP 3: Data Validation
    print("\n[STEP 3/4] Validating data...")
    validator = DataValidator()
    
    try:
        validation_result = validator.validate(extracted_data)
        is_valid = validation_result['is_valid']
        
        print(f"✓ Validation Complete: {validation_result['validation_summary']}")
    except Exception as e:
        print(f"❌ Validation Failed: {e}")
        return
    
    # STEP 4: AP/AR Classification
    print("\n[STEP 4/4] Classifying invoice (AP/AR)...")
    classifier = APARClassifier()
    
    # Configure your company names
    if your_company_names:
        classifier.configure_company_names(your_company_names)
    else:
        # Default configuration
        classifier.configure_company_names(['ABC Company', 'ABC Co'])
    
    try:
        classification_result = classifier.classify(extracted_data, ocr_text)
        
        print(f"✓ Classification Complete: {classification_result['classification']} "
              f"({classification_result['confidence']:.1%} confidence)")
    except Exception as e:
        print(f"❌ Classification Failed: {e}")
        return
    
    # Save complete results
    output_dir = Path('data/processed')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / f"{image_path.stem}_complete.json"
    complete_result = {
        'ocr_metadata': {
            'engine': ocr_metadata.get('selected_engine'),
            'confidence': ocr_confidence,
            'text_length': len(ocr_text)
        },
        'extracted_data': extracted_data,
        'validation': validation_result,
        'classification': classification_result
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(complete_result, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Saved complete results: {output_file}")
    
    # Display Comprehensive Results
    print("\n" + "="*70)
    print("COMPLETE PIPELINE RESULTS")
    print("="*70)
    
    # Pipeline Status
    print(f"\n🔄 PIPELINE STATUS")
    print(f"   OCR:            ✅ {ocr_confidence:.1%}")
    print(f"   Extraction:     ✅ {extraction_confidence:.1%}")
    print(f"   Validation:     {'✅ PASS' if is_valid else '❌ FAIL'}")
    print(f"   Classification: ✅ {classification_result['classification']}")
    
    # Invoice Details
    print(f"\n📋 INVOICE DETAILS")
    print(f"   Number:     {extracted_data.get('transaction_number', 'N/A')}")
    print(f"   Date:       {extracted_data.get('date', 'N/A')}")
    print(f"   Due Date:   {extracted_data.get('due_date', 'N/A')}")
    print(f"   Amount:     ${extracted_data.get('total_amount', 0):.2f} {extracted_data.get('currency', '')}")
    
    # Parties
    print(f"\n👥 PARTIES")
    print(f"   Vendor:   {extracted_data.get('vendor_name', 'N/A')}")
    print(f"   Customer: {extracted_data.get('customer_name', 'N/A')}")
    
    # Classification
    print(f"\n📊 CLASSIFICATION")
    print(f"   Type:       {classification_result['classification']}")
    print(f"   Confidence: {classification_result['confidence']:.1%}")
    print(f"   Status:     {'✅ High Confidence' if classification_result['is_confident'] else '⚠️  Low Confidence'}")
    
    print(f"\n   Meaning:")
    if classification_result['classification'] == 'AP':
        print(f"   → ACCOUNTS PAYABLE - You OWE money (Purchase/Expense)")
        print(f"   → This is a BILL from a vendor/supplier")
        print(f"   → Action: Record as EXPENSE in your books")
    else:
        print(f"   → ACCOUNTS RECEIVABLE - You are OWED money (Sale/Income)")
        print(f"   → This is an INVOICE to a customer")
        print(f"   → Action: Record as REVENUE in your books")
    
    # Classification Reasoning
    if classification_result['reasoning']:
        print(f"\n   Reasoning:")
        for reason in classification_result['reasoning'][:5]:  # Top 5 reasons
            print(f"      {reason}")
    
    # Validation Issues
    if validation_result['errors']:
        print(f"\n❌ VALIDATION ERRORS ({len(validation_result['errors'])})")
        for error in validation_result['errors']:
            print(f"   • {error}")
    
    if validation_result['warnings']:
        print(f"\n⚠️  VALIDATION WARNINGS ({len(validation_result['warnings'])})")
        for warning in validation_result['warnings']:
            print(f"   • {warning}")
    
    # Overall Assessment
    print("\n" + "="*70)
    print("OVERALL ASSESSMENT")
    print("="*70)
    
    if is_valid and classification_result['is_confident'] and extraction_confidence > 0.9:
        print(f"\n🎉 READY FOR BOOKKEEPING!")
        print(f"   All checks passed with high confidence")
        print(f"   Classification: {classification_result['classification']}")
        print(f"   Recommended action: Auto-process to accounting system")
    elif is_valid and extraction_confidence > 0.85:
        print(f"\n✅ GOOD - Minor Review Recommended")
        print(f"   Data is valid but confidence could be higher")
        print(f"   Classification: {classification_result['classification']}")
        print(f"   Recommended action: Quick manual review before processing")
    else:
        print(f"\n⚠️  NEEDS REVIEW")
        print(f"   Issues found that require attention")
        print(f"   Recommended action: Manual review and correction needed")
    
    print("="*70)
    
    return complete_result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Test Complete Pipeline with AP/AR Classification')
    parser.add_argument('--image', type=str, required=True, help='Path to invoice image')
    parser.add_argument('--company', type=str, nargs='+', 
                       help='Your company names (for classification)',
                       default=['ABC Company', 'ABC Co Pte Ltd'])
    
    args = parser.parse_args()
    
    test_complete_pipeline(args.image, args.company)