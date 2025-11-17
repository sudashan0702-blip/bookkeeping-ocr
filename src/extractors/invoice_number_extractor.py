"""
Invoice Number Extractor - Fixed Version
Location: src/extractors/invoice_number_extractor.py
"""

import re
from typing import Dict, Optional
from .base_extractor import BaseExtractor


class InvoiceNumberExtractor(BaseExtractor):
    """Extract invoice/transaction numbers with multi-line support"""
    
    def __init__(self):
        super().__init__()
        
        self.patterns = [
            # Multi-line format: "Invoice No:\nINV-2024-001"
            r'(?i)invoice\s*(?:no\.?|number|#)?\s*:?\s*\n?\s*([A-Z]{2,}[-/]?\d{4}[-/]\d{3,})',
            r'(?i)invoice\s*(?:no\.?|number)?\s*:?\s*([A-Z]{2,}[-/]?\d+)',
            r'(?i)invoice\s*#\s*:?\s*([A-Z0-9\-/]+)',
            r'(?i)inv\.?\s*(?:no\.?)?\s*:?\s*([A-Z0-9\-/]+)',
            r'(?i)(?:bill|receipt)\s*(?:no\.?|#)?\s*:?\s*([A-Z0-9\-/]+)',
            r'(?i)ref(?:erence)?\.?\s*(?:no\.?|#)?\s*:?\s*([A-Z0-9\-/]+)',
            r'\b([A-Z]{3,}[-/]\d{4}[-/]\d{3,})\b',
        ]
    
    def extract(self, text: str, ocr_data: Dict = None) -> Dict:
        """Extract invoice number from text"""
        text_cleaned = re.sub(r'\n+', '\n', text)
        
        result = self.find_pattern(text_cleaned, self.patterns)
        
        if result:
            invoice_number, confidence = result
            invoice_number = invoice_number.strip()
            
            if self._is_valid_invoice_number(invoice_number):
                return {
                    'invoice_number': invoice_number,
                    'confidence': confidence,
                    'found': True
                }
        
        lines = text.split('\n')[:15]
        for line in lines:
            result = self.find_pattern(line, self.patterns)
            if result:
                invoice_number, confidence = result
                invoice_number = invoice_number.strip()
                
                if self._is_valid_invoice_number(invoice_number):
                    return {
                        'invoice_number': invoice_number,
                        'confidence': confidence * 0.9,
                        'found': True
                    }
        
        return {
            'invoice_number': None,
            'confidence': 0.0,
            'found': False,
            'error': 'Invoice number not found'
        }
    
    def _is_valid_invoice_number(self, number: str) -> bool:
        """Validate invoice number format"""
        if not number or len(number) < 3:
            return False
        if not any(c.isdigit() for c in number):
            return False
        if number.replace('-', '').replace('/', '').isdigit() and len(number) < 5:
            return False
        if all(not c.isalnum() for c in number):
            return False
        if number.startswith('-') or number.startswith('/'):
            return False
        return True