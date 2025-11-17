"""
Amount Extractor - Fixed Regex Version
Location: src/extractors/amount_extractor.py
"""

from typing import Dict, List, Optional
import re
from .base_extractor import BaseExtractor


class AmountExtractor(BaseExtractor):
    """Extract monetary amounts with priority on TOTAL"""
    
    def __init__(self):
        super().__init__()
        
        # Fixed patterns - no inline flags, use re.IGNORECASE in search
        self.amount_patterns = {
            'total': [
                # Negative lookbehind to avoid matching "Subtotal"
                r'(?<!sub)(?<!Sub)\btotal\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})',
                r'grand\s+total\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})',
                r'amount\s+due\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})',
                r'total\s+amount\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})',
            ],
            'subtotal': [
                r'sub\s*-?\s*total\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})',
                r'subtotal\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})',
            ],
            'tax': [
                r'gst\s*\(?\d*%?\)?\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})',
                r'sst\s*\(?\d*%?\)?\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})',
                r'tax\s*\(?\d*%?\)?\s*:?\s*\$?\s*([\d,]+\.?\d{0,2})',
            ],
        }
        
        self.tax_rate_patterns = [
            r'gst\s*\(?\s*(\d+(?:\.\d+)?)\s*%\s*\)?',
            r'sst\s*\(?\s*(\d+(?:\.\d+)?)\s*%\s*\)?',
            r'tax\s*\(?\s*(\d+(?:\.\d+)?)\s*%\s*\)?',
        ]
    
    def extract(self, text: str, ocr_data: Dict = None) -> Dict:
        """Extract all monetary amounts from text"""
        
        # Extract TOTAL first (most important)
        total = self._extract_amount(text, self.amount_patterns['total'])
        
        # Extract subtotal
        subtotal = self._extract_amount(text, self.amount_patterns['subtotal'])
        
        # Extract tax
        tax = self._extract_amount(text, self.amount_patterns['tax'])
        
        # Extract tax rate
        tax_rate = self._extract_tax_rate(text)
        
        # Detect currency - FIXED to check Singapore first
        currency = self._detect_currency(text)
        
        # If subtotal is missing but we have total and tax, calculate it
        if subtotal is None and total is not None and tax is not None:
            subtotal = total - tax
        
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
            'amount_validation': validation,  # Changed from 'validation' to match master_extractor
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
        """Detect currency - FIXED priority order"""
        text_upper = text.upper()
        text_lower = text.lower()
        
        # PRIORITY 1: Check for Singapore indicators FIRST
        if 'SINGAPORE' in text_upper or 'singapore' in text_lower:
            return 'SGD'
        
        # PRIORITY 2: GST = Singapore (9% is Singapore rate)
        if 'GST' in text_upper:
            return 'SGD'
        
        # PRIORITY 3: SST = Malaysia
        if 'SST' in text_upper or 'MALAYSIA' in text_upper:
            return 'MYR'
        
        # PRIORITY 4: Explicit currency codes
        if 'SGD' in text_upper or 'S$' in text:
            return 'SGD'
        if 'MYR' in text_upper or 'RM' in text_upper:
            return 'MYR'
        if 'USD' in text_upper or 'US$' in text:
            return 'USD'
        
        # PRIORITY 5: Default to SGD if $ is found
        if '$' in text:
            return 'SGD'
        
        return 'SGD'  # Default
    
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
        
        # Validate subtotal + tax = total
        if subtotal is not None and tax is not None:
            calculated_total = round(subtotal + tax, 2)
            difference = abs(calculated_total - total)
            tolerance = max(total * 0.01, 0.05)
            
            if difference > tolerance:
                validation['is_valid'] = False
                validation['errors'].append(
                    f"Amount mismatch: {subtotal:.2f} + {tax:.2f} = {calculated_total:.2f} ≠ {total:.2f}"
                )
        
        if subtotal is None and total is not None:
            validation['warnings'].append("Subtotal not found, calculated from total - tax")
        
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


# Test the extractor
if __name__ == "__main__":
    print("Testing Amount Extractor:")
    print("=" * 60)
    
    extractor = AmountExtractor()
    
    # Test with actual invoice text
    test_text = """
    Subtotal: $290.00
    GST (9%): $26.10
    TOTAL: $316.10
    Singapore 123456
    """
    
    result = extractor.extract(test_text)
    
    print(f"\nSubtotal: {result['subtotal']}")
    print(f"Tax: {result['tax_amount']} ({result['tax_rate']}%)")
    print(f"Total: {result['total_amount']} {result['currency']}")
    print(f"Valid: {result['amount_validation']['is_valid']}")
    print(f"Confidence: {result['confidence']:.2f}")
    
    if result['amount_validation']['errors']:
        print("Errors:", result['amount_validation']['errors'])
    if result['amount_validation']['warnings']:
        print("Warnings:", result['amount_validation']['warnings'])