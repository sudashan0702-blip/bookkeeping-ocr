"""
Amount Extractor
Extracts monetary amounts (subtotal, tax, total) from OCR text
Location: src/extractors/amount_extractor.py
"""

from typing import Dict, List, Optional
import re
from .base_extractor import BaseExtractor


class AmountExtractor(BaseExtractor):
    """Extract monetary amounts from invoices"""
    
    def __init__(self):
        super().__init__()
        
        # Amount patterns for different fields
        self.amount_patterns = {
            'subtotal': [
                r'(?i)sub\s*-?\s*total\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)subtotal\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)sub\s+total\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)amount\s+before\s+tax\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
            ],
            'tax': [
                r'(?i)gst\s*\(?\d*%?\)?\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)sst\s*\(?\d*%?\)?\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)tax\s*\(?\d*%?\)?\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)vat\s*\(?\d*%?\)?\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)sales\s+tax\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
            ],
            'total': [
                r'(?i)total\s+amount\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)grand\s+total\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)amount\s+due\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)total\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
                r'(?i)balance\s+due\s*:?\s*[$€£¥RM]?\s*([\d,]+\.?\d{0,2})',
            ],
        }
        
        # Tax rate patterns
        self.tax_rate_patterns = [
            r'(?i)gst\s*\(?\s*(\d+(?:\.\d+)?)\s*%\s*\)?',
            r'(?i)sst\s*\(?\s*(\d+(?:\.\d+)?)\s*%\s*\)?',
            r'(?i)tax\s*\(?\s*(\d+(?:\.\d+)?)\s*%\s*\)?',
            r'(?i)vat\s*\(?\s*(\d+(?:\.\d+)?)\s*%\s*\)?',
        ]
    
    def extract(self, text: str, ocr_data: Dict = None) -> Dict:
        """
        Extract all monetary amounts from text
        
        Args:
            text: Raw OCR text
            ocr_data: Optional OCR data with bounding boxes
            
        Returns:
            Dict with extracted amounts and validation status
        """
        # Extract individual amounts
        subtotal = self._extract_amount(text, self.amount_patterns['subtotal'])
        tax = self._extract_amount(text, self.amount_patterns['tax'])
        total = self._extract_amount(text, self.amount_patterns['total'])
        
        # Extract tax rate
        tax_rate = self._extract_tax_rate(text)
        
        # Detect currency
        currency = self._detect_currency(text)
        
        # Validate amounts
        validation = self._validate_amounts(subtotal, tax, total, tax_rate)
        
        # Calculate confidence
        confidence = self._calculate_extraction_confidence(subtotal, tax, total, validation)
        
        return {
            'subtotal': subtotal,
            'tax_amount': tax,
            'total_amount': total,
            'tax_rate': tax_rate,
            'currency': currency,
            'validation': validation,
            'confidence': confidence,
            'found': bool(total),
        }
    
    def _extract_amount(self, text: str, patterns: List[str]) -> Optional[float]:
        """Extract amount using patterns"""
        result = self.find_pattern(text, patterns)
        if result:
            amount_str, _ = result
            return self.normalize_amount(amount_str)
        return None
    
    def _extract_tax_rate(self, text: str) -> Optional[float]:
        """Extract tax rate percentage"""
        result = self.find_pattern(text, self.tax_rate_patterns)
        if result:
            rate_str, _ = result
            try:
                return float(rate_str)
            except ValueError:
                return None
        return None
    
    def _detect_currency(self, text: str) -> str:
        """Detect currency from document"""
        currency_map = {
            'SGD': ['SGD', 'S$', 'Singapore Dollar'],
            'MYR': ['MYR', 'RM', 'Ringgit'],
            'USD': ['USD', 'US$', 'Dollar'],
            'EUR': ['EUR', '€', 'Euro'],
            'GBP': ['GBP', '£', 'Pound'],
        }
        
        text_upper = text.upper()
        
        for currency, indicators in currency_map.items():
            for indicator in indicators:
                if indicator.upper() in text_upper:
                    return currency
        
        return 'SGD'
    
    def _validate_amounts(self, subtotal: Optional[float], tax: Optional[float], 
                         total: Optional[float], tax_rate: Optional[float]) -> Dict:
        """Validate amount relationships"""
        validation = {
            'is_valid': True,
            'errors': [],
            'warnings': []
        }
        
        if total is None:
            validation['is_valid'] = False
            validation['errors'].append("Total amount not found")
            return validation
        
        if total <= 0:
            validation['is_valid'] = False
            validation['errors'].append("Total amount must be positive")
        
        if subtotal is not None and tax is not None:
            calculated_total = subtotal + tax
            difference = abs(calculated_total - total)
            tolerance = total * 0.02
            
            if difference > tolerance:
                validation['is_valid'] = False
                validation['errors'].append(
                    f"Amount mismatch: {subtotal:.2f} + {tax:.2f} = {calculated_total:.2f} ≠ {total:.2f}"
                )
        
        if subtotal is not None and tax is not None and tax_rate is not None:
            expected_tax = subtotal * (tax_rate / 100)
            difference = abs(expected_tax - tax)
            tolerance = max(tax * 0.05, 0.50)
            
            if difference > tolerance:
                validation['warnings'].append(
                    f"Tax calculation may be incorrect: {subtotal:.2f} × {tax_rate}% = {expected_tax:.2f} ≠ {tax:.2f}"
                )
        
        if subtotal is None and total is not None:
            if tax is not None and tax_rate is not None:
                calculated_subtotal = total - tax
                validation['warnings'].append(
                    f"Subtotal not found, calculated as {calculated_subtotal:.2f}"
                )
            else:
                validation['warnings'].append("Subtotal not found in document")
        
        return validation
    
    def _calculate_extraction_confidence(self, subtotal: Optional[float], 
                                        tax: Optional[float], total: Optional[float],
                                        validation: Dict) -> float:
        """Calculate overall extraction confidence"""
        score = 0.0
        
        if total:
            score += 0.4
        if subtotal:
            score += 0.3
        if tax:
            score += 0.2
        
        if validation['is_valid'] and not validation['errors']:
            score += 0.1
        
        return min(score, 1.0)


# Test function
if __name__ == "__main__":
    extractor = AmountExtractor()
    
    test_texts = [
        """
        Subtotal: $290.00
        GST (9%): $26.10
        Total: $316.10
        """,
        """
        Sub-Total: RM 1,500.00
        SST (6%): RM 90.00
        Grand Total: RM 1,590.00
        """,
    ]
    
    print("Testing Amount Extractor:")
    print("=" * 60)
    for i, text in enumerate(test_texts, 1):
        result = extractor.extract(text)
        print(f"\nTest {i}:")
        print(f"Subtotal: {result.get('subtotal')}")
        print(f"Tax: {result.get('tax_amount')} ({result.get('tax_rate')}%)")
        print(f"Total: {result.get('total_amount')} {result.get('currency')}")
        print(f"Valid: {result['validation']['is_valid']}")
        print(f"Confidence: {result.get('confidence'):.2f}")