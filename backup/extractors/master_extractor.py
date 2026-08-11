"""
Master Extractor
Combines all extractors to extract complete invoice data
Location: src/extractors/master_extractor.py
"""

from typing import Dict, Optional
import sys
import importlib
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from extractors.invoice_number_extractor import InvoiceNumberExtractor
from extractors.date_extractor import DateExtractor
from extractors.amount_extractor import AmountExtractor
from extractors.counterparty_extractor import CounterpartyExtractor


class MasterExtractor:
    """Master extractor combining all field extractors"""
    
    def __init__(self):
        self.invoice_extractor = InvoiceNumberExtractor()
        self.date_extractor = DateExtractor()
        self.amount_extractor = AmountExtractor()
        self.counterparty_extractor = CounterpartyExtractor()
    
    def extract_all(self, ocr_text: str, ocr_data: Optional[Dict] = None) -> Dict:
        """
        Extract all fields from OCR text
        
        Args:
            ocr_text: Raw text from OCR
            ocr_data: Optional structured OCR data with bounding boxes
            
        Returns:
            Dict with all extracted invoice data
        """
        print("Extracting invoice data...")
        
        # Extract invoice number
        print("  → Extracting invoice number...")
        invoice_result = self.invoice_extractor.extract(ocr_text, ocr_data)
        
        # Extract dates
        print("  → Extracting dates...")
        date_result = self.date_extractor.extract(ocr_text, ocr_data)
        
        # Extract amounts
        print("  → Extracting amounts...")
        amount_result = self.amount_extractor.extract(ocr_text, ocr_data)
        
        # Extract counterparty info
        print("  → Extracting vendor/customer info...")
        counterparty_result = self.counterparty_extractor.extract(ocr_text, ocr_data)
        
        # Calculate if subtotal is missing
        subtotal = amount_result.get('subtotal')
        if subtotal is None and amount_result.get('total_amount') and amount_result.get('tax_amount'):
            subtotal = amount_result['total_amount'] - amount_result['tax_amount']
            print(f"  → Calculated subtotal: {subtotal:.2f}")
        
        # Build structured result
        extracted_data = {
            # Basic info
            'transaction_number': invoice_result.get('invoice_number'),
            'date': date_result.get('invoice_date'),
            'due_date': date_result.get('due_date'),
            
            # Amounts
            'subtotal': subtotal,
            'tax_amount': amount_result.get('tax_amount'),
            'tax_rate': amount_result.get('tax_rate'),
            'total_amount': amount_result.get('total_amount'),
            'currency': amount_result.get('currency', 'SGD'),
            
            # Parties
            'vendor_name': counterparty_result['vendor'].get('name'),
            'vendor_address': counterparty_result['vendor'].get('address'),
            'vendor_tax_id': counterparty_result['vendor'].get('tax_id'),
            'customer_name': counterparty_result['customer'].get('name'),
            'customer_address': counterparty_result['customer'].get('address'),
            
            # Validation
            'amount_validation': amount_result.get('validation', {}),
            
            # Confidence scores
            'confidence_scores': {
                'invoice_number': invoice_result.get('confidence', 0.0),
                'dates': date_result.get('confidence', 0.0),
                'amounts': amount_result.get('confidence', 0.0),
                'counterparty': counterparty_result.get('confidence', 0.0),
            },
            
            # Overall confidence
            'overall_confidence': self._calculate_overall_confidence(
                invoice_result, date_result, amount_result, counterparty_result
            ),
            
            # Status
            'extraction_status': self._determine_status(
                invoice_result, date_result, amount_result, counterparty_result
            ),
        }
        
        print(f"\n✓ Extraction complete! Overall confidence: {extracted_data['overall_confidence']:.2%}")
        
        return extracted_data
    
    def _calculate_overall_confidence(self, invoice_result: Dict, date_result: Dict,
                                     amount_result: Dict, counterparty_result: Dict) -> float:
        """Calculate weighted overall confidence score"""
        weights = {
            'invoice_number': 0.2,
            'dates': 0.2,
            'amounts': 0.4,  # Most important
            'counterparty': 0.2,
        }
        
        confidence = 0.0
        confidence += invoice_result.get('confidence', 0.0) * weights['invoice_number']
        confidence += date_result.get('confidence', 0.0) * weights['dates']
        confidence += amount_result.get('confidence', 0.0) * weights['amounts']
        confidence += counterparty_result.get('confidence', 0.0) * weights['counterparty']
        
        return confidence
    
    def _determine_status(self, invoice_result: Dict, date_result: Dict,
                         amount_result: Dict, counterparty_result: Dict) -> str:
        """Determine extraction status"""
        # Check critical fields
        has_invoice_number = invoice_result.get('found', False)
        has_date = date_result.get('found', False)
        has_amount = amount_result.get('found', False)
        has_vendor = counterparty_result.get('found', False)
        
        # Check validation
        amounts_valid = amount_result.get('validation', {}).get('is_valid', False)
        
        # Determine status
        critical_fields = [has_invoice_number, has_date, has_amount, has_vendor]
        found_count = sum(critical_fields)
        
        if found_count == 4 and amounts_valid:
            return 'COMPLETE'
        elif found_count >= 3 and has_amount:
            return 'PARTIAL'
        elif found_count >= 2:
            return 'INCOMPLETE'
        else:
            return 'FAILED'
    
    def print_summary(self, extracted_data: Dict):
        """Print formatted summary of extracted data"""
        print("\n" + "=" * 70)
        print("EXTRACTED INVOICE DATA")
        print("=" * 70)
        
        print(f"\n📋 INVOICE DETAILS")
        print(f"   Invoice Number: {extracted_data.get('transaction_number') or 'Not found'}")
        print(f"   Date: {extracted_data.get('date') or 'Not found'}")
        print(f"   Due Date: {extracted_data.get('due_date') or 'Not found'}")
        
        print(f"\n💰 AMOUNTS ({extracted_data.get('currency', 'SGD')})")
        subtotal = extracted_data.get('subtotal')
        tax = extracted_data.get('tax_amount')
        total = extracted_data.get('total_amount')
        tax_rate = extracted_data.get('tax_rate')
        
        print(f"   Subtotal: {f'{subtotal:.2f}' if subtotal else 'Not found'}")
        print(f"   Tax: {f'{tax:.2f}' if tax else 'Not found'} {f'({tax_rate}%)' if tax_rate else ''}")
        print(f"   Total: {f'{total:.2f}' if total else 'Not found'}")
        
        # Validation status
        validation = extracted_data.get('amount_validation', {})
        if validation.get('errors'):
            print(f"   ⚠️  Errors: {', '.join(validation['errors'])}")
        if validation.get('warnings'):
            print(f"   ⚠️  Warnings: {', '.join(validation['warnings'])}")
        
        print(f"\n👤 VENDOR")
        print(f"   Name: {extracted_data.get('vendor_name') or 'Not found'}")
        print(f"   Tax ID: {extracted_data.get('vendor_tax_id') or 'Not found'}")
        
        print(f"\n👥 CUSTOMER")
        print(f"   Name: {extracted_data.get('customer_name') or 'Not found'}")
        
        print(f"\n📊 CONFIDENCE SCORES")
        scores = extracted_data.get('confidence_scores', {})
        for field, score in scores.items():
            bar = '█' * int(score * 20)
            print(f"   {field.replace('_', ' ').title():20s}: {bar:20s} {score:.1%}")
        
        print(f"\n✓ Overall Confidence: {extracted_data.get('overall_confidence', 0):.1%}")
        print(f"✓ Status: {extracted_data.get('extraction_status', 'UNKNOWN')}")
        print("=" * 70)


# Test function
if __name__ == "__main__":
    # Test with sample invoice text
    sample_invoice = """
    ABC Company Pte Ltd
    123 Business Street, Singapore 123456
    GST Reg No: 201234567X
    
    INVOICE
    
    Invoice No: INV-2024-001
    Date: 14 November 2024
    Due Date: 28 November 2024
    
    Bill To:
    XYZ Corporation Sdn Bhd
    456 Client Road
    Kuala Lumpur 50000
    
    Description              Amount
    Professional Services    $290.00
    
    Sub-Total:              $290.00
    GST (9%):               $ 26.10
    Total Amount:           $316.10
    """
    
    print("Testing Master Extractor:")
    print("=" * 70)
    
    extractor = MasterExtractor()
    result = extractor.extract_all(sample_invoice)
    
    # Print formatted summary
    extractor.print_summary(result)
    
    # Print raw JSON
    print("\n📄 RAW JSON OUTPUT:")
    import json
    print(json.dumps(result, indent=2, default=str))