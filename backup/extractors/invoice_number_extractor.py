"""
Invoice Number Extractor - Improved Version
Extracts transaction/invoice numbers from OCR text
"""
import re
from typing import Dict
from .base_extractor import BaseExtractor


class InvoiceNumberExtractor(BaseExtractor):
    """Extract invoice/transaction numbers"""
    
    def __init__(self):
        super().__init__()
        
        # Enhanced patterns - more flexible
        self.patterns = [
            # Standard patterns with optional colon/space
            (r'Invoice\s*(?:No\.?|Number|#)?\s*:?\s*([A-Z0-9]+-[A-Z0-9-]+)', 1.0),
            (r'Bill\s*(?:No\.?|Number)?\s*:?\s*([A-Z0-9]+-[A-Z0-9-]+)', 0.95),
            (r'Receipt\s*(?:No\.?|#)?\s*:?\s*([A-Z0-9]+-[A-Z0-9-]+)', 0.9),
            (r'Ref(?:erence)?\.?\s*:?\s*([A-Z0-9]+-[A-Z0-9-]+)', 0.85),
            (r'Transaction\s*(?:No\.?|ID)?\s*:?\s*([A-Z0-9]+-[A-Z0-9-]+)', 0.9),
            
            # Without hyphens
            (r'Invoice\s*(?:No\.?|Number|#)?\s*:?\s*([A-Z]{3,}[0-9]{3,})', 0.9),
            (r'Bill\s*(?:No\.?|Number)?\s*:?\s*([A-Z]{3,}[0-9]{3,})', 0.85),
            
            # Standalone patterns (lower confidence)
            (r'(?:^|\n)\s*([A-Z]{2,4}-\d{4,}-\d{3,})\s*(?:\n|$)', 0.7),
            (r'(?:^|\n)\s*(INV-[A-Z0-9-]+)\s*(?:\n|$)', 0.75),
        ]
    
    def extract(self, text: str, ocr_data: Dict = None) -> Dict:
        """
        Extract invoice number from text
        
        Args:
            text: OCR text to parse
            
        Returns:
            Dictionary with:
                - invoice_number: Extracted number or None
                - confidence: 0.0 to 1.0
                - found: Boolean
                - error: Error message if not found
        """
        if not text:
            return self._error_result("Empty text provided")
        
        # Try each pattern
        for pattern, base_confidence in self.patterns:
            matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
            
            if matches:
                invoice_number = matches[0].strip()
                
                # Validate format
                if self._validate_invoice_number(invoice_number):
                    # Adjust confidence based on validation
                    confidence = base_confidence
                    
                    # Bonus for good format
                    if '-' in invoice_number and len(invoice_number) >= 8:
                        confidence = min(1.0, confidence + 0.05)
                    
                    return {
                        'invoice_number': invoice_number,
                        'confidence': confidence,
                        'found': True
                    }
        
        return self._error_result("Invoice number not found")
    
    def _validate_invoice_number(self, number: str) -> bool:
        """
        Validate invoice number format
        
        Args:
            number: Invoice number to validate
            
        Returns:
            True if valid format
        """
        if not number or len(number) < 3:
            return False
        
        # Must contain at least one digit
        if not re.search(r'\d', number):
            return False
        
        # Must contain at least one letter OR hyphen
        if not re.search(r'[A-Za-z-]', number):
            return False
        
        # Length check (3-30 chars)
        if len(number) > 30:
            return False
        
        return True
    
    def _error_result(self, error_msg: str) -> Dict:
        """Return error result"""
        return {
            'invoice_number': None,
            'confidence': 0.0,
            'found': False,
            'error': error_msg
        }


# Test the extractor
if __name__ == "__main__":
    print("Testing Invoice Number Extractor:")
    print("=" * 60)
    
    extractor = InvoiceNumberExtractor()
    
    test_cases = [
        "Invoice No: INV-2024-001",
        "Invoice Number: INV-2024-001",
        "Invoice: ABC123",
        "Bill No: B-2024/11/001",
        "Receipt #12345",
        "Ref: REF-2024-XYZ",
        "Invoice Number INV2024001",
        "This is a test document with no invoice number",
        # New test case from your invoice
        """Invoice No:
INV-2024-001
Date:""",
    ]
    
    for text in test_cases:
        result = extractor.extract(text)
        print(f"\nText: {text[:50]}")
        print(f"Result: {result}")