"""
Test the complete OCR + Field Extraction pipeline
Run with: python test_extraction_pipeline.py --image path/to/invoice.png
Or batch: python test_extraction_pipeline.py --batch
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


def test_extraction_pipeline(image_path):
    """Test the complete pipeline: OCR → Field Extraction"""
    
    print("\n" + "="*70)
    print("INVOICE EXTRACTION PIPELINE TEST")
    print("="*70)
    
    image_path = Path(image_path)
    
    if not image_path.exists():
        print(f"❌ Error: Image not found: {image_path}")
        return
    
    print(f"\nProcessing: {image_path}")
    
    # Step 1: Run OCR
    print("\n[STEP 1] Running OCR...")
    ocr_manager = OCRManager()
    
    try:
        # extract_text returns (results_list, metadata_dict)
        ocr_results, ocr_metadata = ocr_manager.extract_text(str(image_path), strategy='best')
        
        # Combine results into full text
        ocr_text = ocr_manager.get_combined_text(ocr_results)
        ocr_confidence = ocr_metadata.get('confidence', 0)
        ocr_engine = ocr_metadata.get('selected_engine', 'Unknown')
        
    except Exception as e:
        print(f"❌ OCR Error: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print(f"✓ OCR Complete")
    print(f"  Engine: {ocr_engine}")
    print(f"  Confidence: {ocr_confidence:.2%}")
    print(f"  Text elements: {len(ocr_results)}")
    print(f"  Text length: {len(ocr_text)} characters")
    
    # Save OCR output
    output_dir = Path('data/processed')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    ocr_output_file = output_dir / f"{image_path.stem}_ocr_text.txt"
    with open(ocr_output_file, 'w', encoding='utf-8') as f:
        f.write(ocr_text)
    print(f"  Saved OCR text: {ocr_output_file}")
    
    # Step 2: Extract fields
    print("\n[STEP 2] Extracting fields...")
    extractor = MasterExtractor()
    
    try:
        extracted_data = extractor.extract_all(ocr_text)
    except Exception as e:
        print(f"❌ Extraction Error: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print(f"✓ Extraction Complete")
    print(f"  Status: {extracted_data.get('extraction_status', 'UNKNOWN')}")
    print(f"  Overall Confidence: {extracted_data.get('overall_confidence', 0):.2%}")
    
    # Save extracted data
    json_output_file = output_dir / f"{image_path.stem}_extracted.json"
    with open(json_output_file, 'w', encoding='utf-8') as f:
        json.dump(extracted_data, f, indent=2, ensure_ascii=False)
    print(f"  Saved JSON: {json_output_file}")
    
    # Step 3: Display results
    print("\n" + "="*70)
    print("EXTRACTED DATA SUMMARY")
    print("="*70)
    
    # Invoice details
    print("\n📋 INVOICE DETAILS")
    print(f"   Number: {extracted_data.get('transaction_number', 'Not found')}")
    print(f"   Date: {extracted_data.get('date', 'Not found')}")
    if extracted_data.get('due_date'):
        print(f"   Due Date: {extracted_data['due_date']}")
    
    # Amounts
    currency = extracted_data.get('currency', '')
    print(f"\n💰 AMOUNTS ({currency})")
    if extracted_data.get('subtotal'):
        print(f"   Subtotal: {extracted_data['subtotal']:.2f}")
    if extracted_data.get('tax_amount'):
        tax_rate = extracted_data.get('tax_rate', 0)
        print(f"   Tax: {extracted_data['tax_amount']:.2f} ({tax_rate}%)")
    if extracted_data.get('total_amount'):
        print(f"   Total: {extracted_data['total_amount']:.2f}")
    
    # Vendor
    if extracted_data.get('vendor_name'):
        print("\n👤 VENDOR")
        print(f"   Name: {extracted_data['vendor_name']}")
        if extracted_data.get('vendor_tax_id'):
            print(f"   Tax ID: {extracted_data['vendor_tax_id']}")
    
    # Customer
    if extracted_data.get('customer_name'):
        print("\n👥 CUSTOMER")
        print(f"   Name: {extracted_data['customer_name']}")
    
    # Validation
    validation = extracted_data.get('amount_validation', {})
    if validation.get('errors'):
        print("\n⚠️  VALIDATION ERRORS")
        for error in validation['errors']:
            print(f"   • {error}")
    if validation.get('warnings'):
        print("\n⚠️  WARNINGS")
        for warning in validation['warnings']:
            print(f"   • {warning}")
    
    # Confidence scores
    print("\n📊 CONFIDENCE SCORES")
    scores = extracted_data.get('confidence_scores', {})
    for field, score in scores.items():
        bar_length = int(score * 20)
        bar = "█" * bar_length + " " * (20 - bar_length)
        print(f"   {field:20s}: {bar} {score:.1%}")
    
    overall = extracted_data.get('overall_confidence', 0)
    print(f"\n✓ Overall Confidence: {overall:.1%}")
    print(f"✓ Status: {extracted_data.get('extraction_status', 'UNKNOWN')}")
    print("="*70)
    
    return extracted_data


def batch_test():
    """Test multiple invoices in data/sample_documents"""
    sample_dir = Path('data/sample_documents')
    
    if not sample_dir.exists():
        print(f"❌ Directory not found: {sample_dir}")
        return
    
    # Find all image files
    image_extensions = ['.png', '.jpg', '.jpeg', '.tif', '.tiff', '.bmp']
    image_files = []
    
    for ext in image_extensions:
        image_files.extend(sample_dir.rglob(f'*{ext}'))
    
    if not image_files:
        print(f"❌ No images found in {sample_dir}")
        return
    
    print(f"\n📁 Found {len(image_files)} images")
    print("="*70)
    
    results = []
    
    for i, image_path in enumerate(image_files, 1):
        print(f"\n[{i}/{len(image_files)}] Processing: {image_path.name}")
        print("-" * 70)
        
        try:
            result = test_extraction_pipeline(image_path)
            if result:
                results.append({
                    'file': image_path.name,
                    'status': result.get('extraction_status', 'UNKNOWN'),
                    'confidence': result.get('overall_confidence', 0)
                })
        except Exception as e:
            print(f"❌ Error processing {image_path.name}: {e}")
            results.append({
                'file': image_path.name,
                'status': 'ERROR',
                'confidence': 0
            })
    
    # Summary
    print("\n" + "="*70)
    print("BATCH PROCESSING SUMMARY")
    print("="*70)
    
    for result in results:
        status_icon = "✓" if result['status'] == 'COMPLETE' else "⚠" if result['status'] == 'PARTIAL' else "❌"
        print(f"{status_icon} {result['file']:40s} {result['status']:12s} {result['confidence']:.1%}")
    
    # Stats
    complete = sum(1 for r in results if r['status'] == 'COMPLETE')
    partial = sum(1 for r in results if r['status'] == 'PARTIAL')
    failed = len(results) - complete - partial
    avg_confidence = sum(r['confidence'] for r in results) / len(results) if results else 0
    
    print("\n📊 STATISTICS")
    print(f"   Complete: {complete}/{len(results)}")
    print(f"   Partial:  {partial}/{len(results)}")
    print(f"   Failed:   {failed}/{len(results)}")
    print(f"   Average Confidence: {avg_confidence:.1%}")
    print("="*70)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Test OCR + Field Extraction Pipeline')
    parser.add_argument('--image', type=str, help='Path to invoice image')
    parser.add_argument('--batch', action='store_true', help='Process all images in sample_documents/')
    
    args = parser.parse_args()
    
    if args.batch:
        batch_test()
    elif args.image:
        test_extraction_pipeline(args.image)
    else:
        parser.print_help()
        print("\n💡 Examples:")
        print("   python test_extraction_pipeline.py --image data/sample_documents/test_invoice.png")
        print("   python test_extraction_pipeline.py --batch")