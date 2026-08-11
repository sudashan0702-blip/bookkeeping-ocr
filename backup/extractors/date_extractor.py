"""
Date Extractor
Extracts and normalizes dates from OCR text
Location: src/extractors/date_extractor.py
"""

from typing import Dict, Optional, List
from datetime import datetime, timedelta
import re
from .base_extractor import BaseExtractor


class DateExtractor(BaseExtractor):
    """Extract and normalize dates from text"""
    
    def __init__(self):
        super().__init__()
        
        # Date patterns ordered by specificity
        self.date_patterns = [
            # ISO format: YYYY-MM-DD or YYYY/MM/DD
            (r'(\d{4}[-/]\d{1,2}[-/]\d{1,2})', '%Y-%m-%d', '%Y/%m/%d'),
            
            # DD/MM/YYYY or DD-MM-YYYY
            (r'(\d{1,2}[-/]\d{1,2}[-/]\d{4})', '%d/%m/%Y', '%d-%m-%Y'),
            
            # DD Month YYYY (e.g., 14 November 2024)
            (r'(\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4})', 
             '%d %B %Y', '%d %b %Y'),
            
            # Month DD, YYYY (e.g., November 14, 2024)
            (r'((?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4})',
             '%B %d, %Y', '%b %d, %Y', '%B %d %Y', '%b %d %Y'),
            
            # DD/MM/YY (two-digit year)
            (r'(\d{1,2}[-/]\d{1,2}[-/]\d{2})(?!\d)', '%d/%m/%y', '%d-%m-%y'),
        ]
        
        # Context keywords for different date types
        self.date_contexts = {
            'invoice_date': ['invoice date', 'date', 'issued', 'bill date', 'dated'],
            'due_date': ['due date', 'payment due', 'due by', 'pay by'],
            'delivery_date': ['delivery date', 'delivered', 'shipped'],
        }
    
    def extract(self, text: str, ocr_data: Dict = None) -> Dict:
        """
        Extract dates from text
        
        Args:
            text: Raw OCR text
            ocr_data: Optional OCR data with bounding boxes
            
        Returns:
            Dict with extracted dates and confidence
        """
        # Find all dates in text
        all_dates = self._find_all_dates(text)
        
        if not all_dates:
            return {
                'invoice_date': None,
                'due_date': None,
                'dates_found': [],
                'confidence': 0.0,
                'found': False,
                'error': 'No dates found'
            }
        
        # Classify dates by context
        classified_dates = self._classify_dates(text, all_dates)
        
        return {
            'invoice_date': classified_dates.get('invoice_date'),
            'due_date': classified_dates.get('due_date'),
            'delivery_date': classified_dates.get('delivery_date'),
            'dates_found': all_dates,
            'confidence': 0.9 if classified_dates.get('invoice_date') else 0.7,
            'found': True
        }
    
    def _find_all_dates(self, text: str) -> List[Dict]:
        """Find all dates in text"""
        found_dates = []
        
        for pattern_tuple in self.date_patterns:
            pattern = pattern_tuple[0]
            date_formats = pattern_tuple[1:]
            
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                date_str = match.group(1)
                parsed_date = self._parse_date(date_str, date_formats)
                
                if parsed_date and self._is_valid_date(parsed_date):
                    found_dates.append({
                        'raw': date_str,
                        'normalized': parsed_date.strftime('%Y-%m-%d'),
                        'parsed': parsed_date,
                        'position': match.start()
                    })
        
        # Remove duplicates (same normalized date)
        unique_dates = []
        seen_normalized = set()
        for date_info in found_dates:
            if date_info['normalized'] not in seen_normalized:
                unique_dates.append(date_info)
                seen_normalized.add(date_info['normalized'])
        
        return sorted(unique_dates, key=lambda x: x['position'])
    
    def _parse_date(self, date_str: str, formats: tuple) -> Optional[datetime]:
        """Parse date string with multiple format attempts"""
        for fmt in formats:
            try:
                parsed = datetime.strptime(date_str, fmt)
                
                # Handle two-digit years
                if parsed.year < 100:
                    if parsed.year < 50:
                        parsed = parsed.replace(year=parsed.year + 2000)
                    else:
                        parsed = parsed.replace(year=parsed.year + 1900)
                
                return parsed
            except (ValueError, IndexError):
                continue
        return None
    
    def _is_valid_date(self, date: datetime) -> bool:
        """Validate that date is reasonable for an invoice"""
        now = datetime.now()
        
        # Not in future (allow 1 day buffer for timezone)
        if date > now + timedelta(days=1):
            return False
        
        # Not too old (10 years)
        if date < now - timedelta(days=3650):
            return False
        
        return True
    
    def _classify_dates(self, text: str, dates: List[Dict]) -> Dict:
        """Classify dates based on context"""
        result = {}
        
        if not dates:
            return result
        
        text_lower = text.lower()
        
        # Try to find dates with context keywords
        for date_type, keywords in self.date_contexts.items():
            for keyword in keywords:
                keyword_pos = text_lower.find(keyword)
                if keyword_pos != -1:
                    # Find closest date after keyword
                    closest_date = None
                    min_distance = float('inf')
                    
                    for date_info in dates:
                        distance = date_info['position'] - keyword_pos
                        if 0 <= distance < min_distance and distance < 100:
                            closest_date = date_info['normalized']
                            min_distance = distance
                    
                    if closest_date:
                        result[date_type] = closest_date
                        break
        
        # If no invoice date found, use first date
        if 'invoice_date' not in result and dates:
            result['invoice_date'] = dates[0]['normalized']
        
        # If no due date found but have invoice date, try to find later date
        if 'due_date' not in result and 'invoice_date' in result:
            invoice_dt = datetime.strptime(result['invoice_date'], '%Y-%m-%d')
            for date_info in dates:
                if date_info['parsed'] > invoice_dt:
                    result['due_date'] = date_info['normalized']
                    break
        
        return result


# Test function
if __name__ == "__main__":
    extractor = DateExtractor()
    
    test_texts = [
        "Invoice Date: 14 November 2024\nDue Date: 28 November 2024",
        "Date: 2024-11-14\nPayment Due: 2024-11-28",
        "Issued: 14/11/2024\nDue by: 28/11/2024",
        "November 14, 2024",
        "14-11-2024",
    ]
    
    print("Testing Date Extractor:")
    print("=" * 60)
    for text in test_texts:
        result = extractor.extract(text)
        print(f"\nText: {text}")
        print(f"Invoice Date: {result.get('invoice_date')}")
        print(f"Due Date: {result.get('due_date')}")
        print(f"Confidence: {result.get('confidence')}")