"""
Document Processor
Main orchestrator that runs the complete pipeline:
OCR → Extract → Validate → Classify → Categorize → Save to Database
"""

import os
import json
from datetime import datetime
from pathlib import Path

from src.ocr.ocr_manager import OCRManager
from src.extractors.master_extractor import MasterExtractor
from src.validators.data_validator import DataValidator
from src.processors.ap_ar_classifier import APARClassifier
from src.processors.category_mapper import CategoryMapper
from src.database.transaction_crud import TransactionCRUD
from src.database.counterparty_crud import CounterpartyCRUD
from src.database.connection import SessionLocal


class DocumentProcessor:
    """
    Complete document processing pipeline
    Processes invoice/receipt and saves to database
    """
    
    def __init__(self):
        """Initialize all components"""
        self.ocr_manager = OCRManager()
        self.extractor = MasterExtractor()
        self.validator = DataValidator()
        self.classifier = APARClassifier()
        self.mapper = CategoryMapper()
        
    def process_document(self, file_path: str, company_names: list = None):
        """
        Process a single document through complete pipeline
        
        Args:
            file_path: Path to invoice/receipt file
            company_names: List of your company names for AP/AR classification
            
        Returns:
            dict: Complete processing results
        """
        result = {
            'file_path': file_path,
            'filename': os.path.basename(file_path),
            'status': 'pending',
            'timestamp': datetime.now().isoformat(),
            'steps': {}
        }
        
        try:
            # ============================================
            # STEP 1: OCR
            # ============================================
            print("\n[STEP 1/6] Running OCR...")
            ocr_result = self.ocr_manager.extract_text(file_path)
            
            if not ocr_result:
                result['status'] = 'failed'
                result['error'] = 'OCR failed - could not extract text'
                return result
            
            # extract_text returns (ocr_items_list, metadata_dict)
            ocr_items = ocr_result[0] if isinstance(ocr_result, tuple) and len(ocr_result) > 0 else []
            ocr_metadata = ocr_result[1] if isinstance(ocr_result, tuple) and len(ocr_result) > 1 else {}
            
            # Extract text from all OCR items
            full_text = '\n'.join([item.get('text', '') for item in ocr_items if isinstance(item, dict) and item.get('text')])
            
            if not full_text:
                result['status'] = 'failed'
                result['error'] = 'OCR returned no text'
                return result
            
            ocr_confidence = ocr_metadata.get('confidence', 0.95)
            result['steps']['ocr'] = {
                'engine': ocr_metadata.get('selected_engine', 'PaddleOCR'),
                'confidence': ocr_confidence,
                'text_length': len(full_text)
            }
            print(f"   ✓ OCR: {ocr_confidence:.1%} confidence ({len(full_text)} characters)")
            
            # ============================================
            # STEP 2: EXTRACT DATA
            # ============================================
            print("\n[STEP 2/6] Extracting fields...")
            extracted = self.extractor.extract_all(full_text)
            
            if not extracted or extracted.get('extraction_status') == 'FAILED':
                result['status'] = 'failed'
                result['error'] = 'Data extraction failed'
                return result
                
            result['steps']['extraction'] = {
                'confidence': extracted['overall_confidence'],
                'status': extracted.get('extraction_status', 'UNKNOWN')
            }
            print(f"   ✓ Extraction: {extracted['overall_confidence']:.1%} confidence")
            
            # ============================================
            # STEP 3: VALIDATE
            # ============================================
            print("\n[STEP 3/6] Validating data...")
            validation = self.validator.validate(extracted)
            
            result['steps']['validation'] = {
                'is_valid': validation.get('is_valid', False),
                'errors': validation.get('errors', []),
                'warnings': validation.get('warnings', [])
            }
            
            if validation.get('is_valid'):
                print(f"   ✓ Validation: ✅ Passed")
            else:
                print(f"   ⚠ Validation: {len(validation.get('errors', []))} error(s)")
            
            # ============================================
            # STEP 4: CLASSIFY AP/AR
            # ============================================
            print("\n[STEP 4/6] Classifying (AP/AR)...")
            classification = self.classifier.classify(
                extracted,
                ocr_text=full_text
            )
            
            result['steps']['classification'] = {
                'type': classification.get('classification', 'UNKNOWN'),
                'confidence': classification.get('confidence', 0.0)
            }
            print(f"   ✓ Classification: {classification.get('classification', 'UNKNOWN')} ({classification.get('confidence', 0.0):.1%})")
            
            # ============================================
            # STEP 5: CATEGORIZE
            # ============================================
            print("\n[STEP 5/6] Mapping to category...")
            
            category_result = self.mapper.categorize(
                extracted_data=extracted,
                classification=classification,
                ocr_text=full_text
            )
            
            result['steps']['categorization'] = {
                'category_code': category_result.get('category_code', ''),
                'category_name': category_result.get('category_name', ''),
                'confidence': category_result.get('confidence', 0.0)
            }
            print(f"   ✓ Category: {category_result.get('category_code', '')} - {category_result.get('category_name', '')}")
            
            # ============================================
            # STEP 6: SAVE TO DATABASE
            # ============================================
            print("\n[STEP 6/6] Saving to database...")
            db = SessionLocal()
            
            try:
                # Prepare transaction data
                vendor_name = extracted.get('vendor_name', '')
                description = extracted.get('description', '')
                
                transaction_data = {
                    'transaction_number': extracted.get('transaction_number'),
                    'transaction_date': extracted.get('date'),
                    'description': description or (f"Payment from {extracted.get('customer_name', 'Unknown')}" if classification.get('classification') == 'AR' else f"Payment to {vendor_name}"),
                    'category': category_result.get('category_name', ''),
                    'account_code': category_result.get('category_code', ''),
                    'type': classification.get('classification', 'AP'),
                    'amount': extracted.get('subtotal') or extracted.get('total_amount'),
                    'tax_amount': extracted.get('tax_amount'),
                    'tax_rate': extracted.get('tax_rate'),
                    'total_amount': extracted.get('total_amount'),
                    'currency': extracted.get('currency', 'SGD'),
                    'counterparty_name': vendor_name if classification.get('classification') == 'AP' else extracted.get('customer_name'),
                    'counterparty_tax_id': extracted.get('vendor_tax_id') if classification.get('classification') == 'AP' else extracted.get('customer_tax_id'),
                    'document_url': file_path,
                    'document_type': 'invoice',
                    'original_filename': os.path.basename(file_path),
                    'processing_status': 'completed' if validation.get('is_valid') else 'requires_review',
                    'confidence_score': (
                        ocr_confidence * 0.4 +
                        extracted.get('overall_confidence', 0.0) * 0.3 +
                        classification.get('confidence', 0.0) * 0.2 +
                        category_result.get('confidence', 0.0) * 0.1
                    ),
                    'requires_review': (not validation.get('is_valid', False) or 
                                       extracted.get('overall_confidence', 0.0) < 0.7 or
                                       classification.get('confidence', 0.0) < 0.7),
                    'ocr_engine': ocr_metadata.get('selected_engine', 'PaddleOCR')
                }
                
                # Save transaction
                transaction = TransactionCRUD.create(db, transaction_data)
                
                # Update/create counterparty
                if transaction_data['counterparty_name']:
                    CounterpartyCRUD.get_or_create(
                        db,
                        name=transaction_data['counterparty_name'],
                        counterparty_type='vendor' if classification.get('type') == 'AP' else 'customer',
                        default_category=category_result.get('category_name', ''),
                        default_account_code=category_result.get('category_code', ''),
                        country='SG'
                    )
                
                result['status'] = 'success'
                result['transaction_id'] = transaction.id
                result['transaction_data'] = {
                    'id': transaction.id,
                    'number': transaction.transaction_number,
                    'date': str(transaction.transaction_date),
                    'amount': float(transaction.total_amount) if transaction.total_amount else 0,
                    'type': transaction.type,
                    'category': transaction.category,
                    'requires_review': transaction.requires_review
                }
                
                print(f"   ✓ Saved: Transaction ID {transaction.id}")
                
            finally:
                db.close()
            
            # ============================================
            # FINAL RESULT
            # ============================================
            result['extracted_data'] = extracted
            result['classification'] = classification
            result['categorization'] = category_result
            result['validation'] = validation
            
            return result
            
        except Exception as e:
            result['status'] = 'failed'
            result['error'] = str(e)
            print(f"\n❌ Processing failed: {e}")
            import traceback
            traceback.print_exc()
            return result
    
    def save_results(self, result: dict, output_dir: str = 'data/processed'):
        """
        Save processing results to JSON file
        
        Args:
            result: Processing result dictionary
            output_dir: Directory to save results
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Create filename
        filename = Path(result['filename']).stem + '_processed.json'
        output_path = os.path.join(output_dir, filename)
        
        # Save JSON
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, default=str)
        
        print(f"\n💾 Saved results: {output_path}")
        return output_path


# Test/CLI interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Process invoice/receipt document')
    parser.add_argument('--file', required=True, help='Path to document file')
    parser.add_argument('--company', nargs='+', help='Your company names for AP/AR classification')
    parser.add_argument('--save', action='store_true', help='Save results to JSON')
    
    args = parser.parse_args()
    
    print("="*70)
    print("DOCUMENT PROCESSOR - Complete Pipeline")
    print("="*70)
    
    processor = DocumentProcessor()
    result = processor.process_document(args.file, args.company)
    
    if args.save:
        processor.save_results(result)
    
    print("\n" + "="*70)
    print("PROCESSING COMPLETE")
    print("="*70)
    print(f"Status: {result['status']}")
    if result['status'] == 'success':
        print(f"Transaction ID: {result['transaction_id']}")
        print(f"Type: {result['classification'].get('classification')}")
        print(f"Category: {result['categorization'].get('category_name')}")
        print(f"Amount: {result['transaction_data']['amount']}")
    else:
        print(f"Error: {result.get('error', 'Unknown error')}")
    print("="*70)