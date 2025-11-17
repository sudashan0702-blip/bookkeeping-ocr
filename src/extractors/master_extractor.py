"""
Master Extractor - Clean Version
Location: src/extractors/master_extractor.py
"""

from typing import Dict, Optional
from .invoice_number_extractor import InvoiceNumberExtractor
from .date_extractor import DateExtractor
from .amount_extractor import AmountExtractor
from .counterparty_extractor import CounterpartyExtractor


class MasterExtractor:
    """Master extractor combining all field extractors"""
    
    def __init__(self):
        self.invoice_extractor = InvoiceNumberExtractor()
        self.date_extractor = DateExtractor()
        self.amount_extractor = AmountExtractor()
        self.counterparty_extractor = CounterpartyExtractor()
    
    def extract_all(self, ocr_text: str, ocr_data: Optional[Dict] = None) -> Dict:
        """Extract all fields from OCR text"""
        print("Extracting invoice data...")
        
        print("  → Extracting invoice number...")
        invoice_result = self.invoice_extractor.extract(ocr_text, ocr_data)
        
        print("  → Extracting dates...")
        date_result = self.date_extractor.extract(ocr_text, ocr_data)
        
        print("  → Extracting amounts...")
        amount_result = self.amount_extractor.extract(ocr_text, ocr_data)
        
        print("  → Extracting vendor/customer info...")
        counterparty_result = self.counterparty_extractor.extract(ocr_text, ocr_data)
        
        # Calculate if subtotal is missing
        subtotal = amount_result.get('subtotal')
        if subtotal is None and amount_result.get('total_amount') and amount_result.get('tax_amount'):
            subtotal = amount_result['total_amount'] - amount_result['tax_amount']
            print(f"  → Calculated subtotal: {subtotal:.2f}")
        
        extracted_data = {
            'transaction_number': invoice_result.get('invoice_number'),
            'date': date_result.get('invoice_date'),
            'due_date': date_result.get('due_date'),
            'subtotal': subtotal,
            'tax_amount': amount_result.get('tax_amount'),
            'tax_rate': amount_result.get('tax_rate'),
            'total_amount': amount_result.get('total_amount'),
            'currency': amount_result.get('currency', 'SGD'),
            'vendor_name': counterparty_result['vendor'].get('name'),
            'vendor_address': counterparty_result['vendor'].get('address'),
            'vendor_tax_id': counterparty_result['vendor'].get('tax_id'),
            'customer_name': counterparty_result['customer'].get('name'),
            'customer_address': counterparty_result['customer'].get('address'),
            'amount_validation': amount_result.get('validation', {}),
            'confidence_scores': {
                'invoice_number': invoice_result.get('confidence', 0.0),
                'dates': date_result.get('confidence', 0.0),
                'amounts': amount_result.get('confidence', 0.0),
                'counterparty': counterparty_result.get('confidence', 0.0),
            },
            'overall_confidence': self._calculate_overall_confidence(
                invoice_result, date_result, amount_result, counterparty_result
            ),
            'extraction_status': self._determine_status(
                invoice_result, date_result, amount_result, counterparty_result
            ),
        }
        
        print(f"\n✓ Extraction complete! Overall confidence: {extracted_data['overall_confidence']:.2%}")
        
        return extracted_data
    
    def _calculate_overall_confidence(self, invoice_result, date_result, amount_result, counterparty_result) -> float:
        """Calculate weighted overall confidence"""
        weights = {'invoice_number': 0.2, 'dates': 0.2, 'amounts': 0.4, 'counterparty': 0.2}
        
        confidence = 0.0
        confidence += invoice_result.get('confidence', 0.0) * weights['invoice_number']
        confidence += date_result.get('confidence', 0.0) * weights['dates']
        confidence += amount_result.get('confidence', 0.0) * weights['amounts']
        confidence += counterparty_result.get('confidence', 0.0) * weights['counterparty']
        
        return confidence
    
    def _determine_status(self, invoice_result, date_result, amount_result, counterparty_result) -> str:
        """Determine extraction status"""
        has_invoice_number = invoice_result.get('found', False)
        has_date = date_result.get('found', False)
        has_amount = amount_result.get('found', False)
        has_vendor = counterparty_result.get('found', False)
        amounts_valid = amount_result.get('validation', {}).get('is_valid', False)
        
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