"""
FINAL COMPLETE PIPELINE TEST
OCR → Extraction → Validation → Classification → Categorization
Run with: python test_final_pipeline.py --image path/to/invoice.png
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
from processors.category_mapper import CategoryMapper


def process_invoice(image_path, your_company_names=None):
    """
    Complete invoice processing pipeline
    Returns structured accounting data ready for bookkeeping
    """
    
    print("\n" + "="*80)
    print("COMPLETE BOOKKEEPING OCR PIPELINE")
    print("OCR → Extraction → Validation → AP/AR → Categorization")
    print("="*80)
    
    image_path = Path(image_path)
    
    if not image_path.exists():
        print(f"❌ Error: Image not found: {image_path}")
        return None
    
    print(f"\n📄 Processing: {image_path.name}")
    
    # STEP 1: OCR
    print("\n[STEP 1/5] Running OCR...")
    ocr_manager = OCRManager()
    
    try:
        ocr_results, ocr_metadata = ocr_manager.extract_text(str(image_path), strategy='best')
        ocr_text = ocr_manager.get_combined_text(ocr_results)
        ocr_confidence = ocr_metadata.get('confidence', 0)
        
        print(f"   ✓ OCR: {ocr_confidence:.1%} confidence ({len(ocr_text)} chars)")
    except Exception as e:
        print(f"   ❌ OCR Failed: {e}")
        return None
    
    # STEP 2: Field Extraction
    print("\n[STEP 2/5] Extracting fields...")
    extractor = MasterExtractor()
    
    try:
        extracted_data = extractor.extract_all(ocr_text)
        extraction_confidence = extracted_data.get('overall_confidence', 0)
        
        print(f"   ✓ Extraction: {extraction_confidence:.1%} confidence")
    except Exception as e:
        print(f"   ❌ Extraction Failed: {e}")
        return None
    
    # STEP 3: Data Validation
    print("\n[STEP 3/5] Validating data...")
    validator = DataValidator()
    
    try:
        validation_result = validator.validate(extracted_data)
        is_valid = validation_result['is_valid']
        
        print(f"   ✓ Validation: {validation_result['validation_summary']}")
    except Exception as e:
        print(f"   ❌ Validation Failed: {e}")
        return None
    
    # STEP 4: AP/AR Classification
    print("\n[STEP 4/5] Classifying (AP/AR)...")
    classifier = APARClassifier()
    
    if your_company_names:
        classifier.configure_company_names(your_company_names)
    else:
        classifier.configure_company_names(['ABC Company', 'ABC Co'])
    
    try:
        classification_result = classifier.classify(extracted_data, ocr_text)
        ap_or_ar = classification_result['classification']
        classification_confidence = classification_result['confidence']
        
        print(f"   ✓ Classification: {ap_or_ar} ({classification_confidence:.1%})")
    except Exception as e:
        print(f"   ❌ Classification Failed: {e}")
        return None
    
    # STEP 5: Category Mapping
    print("\n[STEP 5/5] Mapping to category...")
    mapper = CategoryMapper()
    
    try:
        category_result = mapper.categorize(extracted_data, classification_result, ocr_text)
        category_code = category_result['category_code']
        category_name = category_result['category_name']
        category_confidence = category_result['confidence']
        
        print(f"   ✓ Category: {category_code} - {category_name} ({category_confidence:.1%})")
    except Exception as e:
        print(f"   ❌ Categorization Failed: {e}")
        return None
    
    # Save complete results
    output_dir = Path('data/processed')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / f"{image_path.stem}_final.json"
    complete_result = {
        'ocr_metadata': {
            'engine': ocr_metadata.get('selected_engine'),
            'confidence': ocr_confidence,
            'text_length': len(ocr_text)
        },
        'extracted_data': extracted_data,
        'validation': validation_result,
        'classification': classification_result,
        'categorization': category_result,
        'accounting_entry': {
            'transaction_type': ap_or_ar,
            'account_code': category_code,
            'account_name': category_name,
            'amount': extracted_data.get('total_amount'),
            'currency': extracted_data.get('currency'),
            'date': extracted_data.get('date'),
            'reference': extracted_data.get('transaction_number'),
            'counterparty': (extracted_data.get('vendor_name') if ap_or_ar == 'AP' 
                           else extracted_data.get('customer_name'))
        }
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(complete_result, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Saved: {output_file}")
    
    # Display Results
    display_results(complete_result)
    
    return complete_result


def display_results(result):
    """Display comprehensive results"""
    
    print("\n" + "="*80)
    print("COMPLETE PROCESSING RESULTS")
    print("="*80)
    
    ocr = result['ocr_metadata']
    extracted = result['extracted_data']
    validation = result['validation']
    classification = result['classification']
    category = result['categorization']
    accounting = result['accounting_entry']
    
    # Pipeline Status
    print(f"\n🔄 PIPELINE STATUS")
    print(f"   OCR:            ✅ {ocr['confidence']:.1%}")
    print(f"   Extraction:     ✅ {extracted.get('overall_confidence', 0):.1%}")
    print(f"   Validation:     {'✅ PASS' if validation['is_valid'] else '❌ FAIL'}")
    print(f"   Classification: ✅ {classification['classification']}")
    print(f"   Categorization: ✅ {category['category_code']}")
    
    # Invoice Details
    print(f"\n📋 INVOICE DETAILS")
    print(f"   Reference:  {extracted.get('transaction_number', 'N/A')}")
    print(f"   Date:       {extracted.get('date', 'N/A')}")
    print(f"   Due Date:   {extracted.get('due_date', 'N/A')}")
    print(f"   Amount:     ${extracted.get('total_amount', 0):.2f} {extracted.get('currency', '')}")
    
    # Parties
    print(f"\n👥 PARTIES")
    if classification['classification'] == 'AP':
        print(f"   From (Vendor):  {extracted.get('vendor_name', 'N/A')}")
        print(f"   To (You):       {extracted.get('customer_name', 'N/A')}")
    else:
        print(f"   From (You):     {extracted.get('vendor_name', 'N/A')}")
        print(f"   To (Customer):  {extracted.get('customer_name', 'N/A')}")
    
    # Classification
    print(f"\n📊 TRANSACTION CLASSIFICATION")
    print(f"   Type:       {classification['classification']}")
    print(f"   Confidence: {classification['confidence']:.1%}")
    
    if classification['classification'] == 'AP':
        print(f"   Meaning:    You OWE money (Bill/Expense)")
    else:
        print(f"   Meaning:    You are OWED money (Invoice/Revenue)")
    
    # Categorization
    print(f"\n📁 ACCOUNTING CATEGORY")
    print(f"   Code:       {category['category_code']}")
    print(f"   Name:       {category['category_name']}")
    print(f"   Confidence: {category['confidence']:.1%}")
    print(f"   Method:     {category['method']}")
    
    if category.get('suggestions'):
        print(f"\n   Alternatives:")
        for sugg in category['suggestions'][:3]:
            print(f"      • {sugg['category_code']}: {sugg['category_name']} ({sugg['confidence']:.1%})")
    
    # Accounting Entry (Ready for Journal)
    print(f"\n💼 ACCOUNTING ENTRY (Ready for Journal)")
    print(f"   {'─'*76}")
    
    if accounting['transaction_type'] == 'AP':
        # Debit Expense, Credit AP
        print(f"   Debit:   {accounting['account_code']} - {accounting['account_name']}")
        print(f"            Amount: ${accounting['amount']:.2f}")
        print(f"   Credit:  2000 - Accounts Payable")
        print(f"            Amount: ${accounting['amount']:.2f}")
    else:
        # Debit AR, Credit Revenue
        print(f"   Debit:   1200 - Accounts Receivable")
        print(f"            Amount: ${accounting['amount']:.2f}")
        print(f"   Credit:  {accounting['account_code']} - {accounting['account_name']}")
        print(f"            Amount: ${accounting['amount']:.2f}")
    
    print(f"   {'─'*76}")
    print(f"   Date:      {accounting['date']}")
    print(f"   Reference: {accounting['reference']}")
    print(f"   Memo:      Payment {'to' if accounting['transaction_type'] == 'AP' else 'from'} {accounting['counterparty']}")
    
    # Validation Issues
    if validation.get('errors'):
        print(f"\n❌ VALIDATION ERRORS")
        for error in validation['errors']:
            print(f"   • {error}")
    
    if validation.get('warnings'):
        print(f"\n⚠️  VALIDATION WARNINGS")
        for warning in validation['warnings']:
            print(f"   • {warning}")
    
    # Overall Assessment
    print("\n" + "="*80)
    print("FINAL ASSESSMENT")
    print("="*80)
    
    is_valid = validation['is_valid']
    high_extraction = extracted.get('overall_confidence', 0) > 0.9
    high_classification = classification['confidence'] > 0.75
    high_category = category['confidence'] > 0.7
    
    if is_valid and high_extraction and high_classification and high_category:
        print(f"\n🎉 READY FOR AUTOMATIC PROCESSING!")
        print(f"   ✅ All systems confident")
        print(f"   ✅ Validation passed")
        print(f"   ✅ Journal entry ready")
        print(f"\n   📊 Recommended Action: AUTO-POST to accounting system")
    elif is_valid and high_extraction:
        print(f"\n✅ GOOD - Quick Review Recommended")
        print(f"   ✅ Data is valid and extracted well")
        if not high_category:
            print(f"   ⚠️  Category confidence could be higher")
        print(f"\n   📊 Recommended Action: Quick manual review of category")
    else:
        print(f"\n⚠️  NEEDS REVIEW")
        print(f"   Issues found that require attention")
        print(f"\n   📊 Recommended Action: Manual review and correction")
    
    print("="*80)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Complete Invoice Processing Pipeline with Categorization'
    )
    parser.add_argument('--image', type=str, required=True, 
                       help='Path to invoice image')
    parser.add_argument('--company', type=str, nargs='+', 
                       help='Your company names (for AP/AR classification)',
                       default=['ABC Company', 'ABC Co Pte Ltd'])
    
    args = parser.parse_args()
    
    result = process_invoice(args.image, args.company)
    
    if result:
        print(f"\n✅ Processing complete! Check data/processed/ for full results.")
    else:
        print(f"\n❌ Processing failed. Check errors above.")