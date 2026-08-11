"""
Counterparty Extractor
Extracts vendor/customer names and details from OCR text
Location: src/extractors/counterparty_extractor.py
"""

from typing import Dict, List, Optional
import re
from .base_extractor import BaseExtractor


class CounterpartyExtractor(BaseExtractor):
    """Extract vendor and customer information"""
    
    def __init__(self):
        super().__init__()
        
        # Company suffixes (Singapore/Malaysia)
        self.company_suffixes = [
            'Pte Ltd', 'Pte. Ltd.', 'Private Limited',
            'Sdn Bhd', 'Sdn. Bhd.', 'Sendirian Berhad',
            'Berhad', 'Bhd', 'Limited', 'Ltd',
            'Corporation', 'Corp', 'Incorporated', 'Inc',
            'LLP', 'LP', 'LLC', 'Co.', 'Company'
        ]
        
        # Context keywords
        self.vendor_keywords = [
            'from', 'seller', 'supplier', 'vendor', 'billed by',
            'issued by', 'sold by', 'provider'
        ]
        
        self.customer_keywords = [
            'to', 'bill to', 'billed to', 'customer', 'client',
            'buyer', 'sold to', 'ship to', 'invoice to'
        ]
        
        # Tax ID patterns
        self.tax_id_patterns = [
            r'(?i)(?:GST|Tax)\s*(?:Reg\.?|Registration)?\s*(?:No\.?|Number)?\s*:?\s*([A-Z0-9\-]{8,})',
            r'(?i)(?:Company|Business)\s*(?:Reg\.?|Registration)?\s*(?:No\.?|Number)?\s*:?\s*([A-Z0-9\-]{8,})',
            r'(?i)UEN\s*:?\s*([A-Z0-9]{9,10})',
            r'(?i)ROC\s*(?:No\.?|Number)?\s*:?\s*([A-Z0-9\-]{8,})',
        ]
    
    def extract(self, text: str, ocr_data: Dict = None) -> Dict:
        """Extract vendor and customer information"""
        lines = text.split('\n')
        
        vendor_info = self._extract_vendor(lines[:15])
        customer_info = self._extract_customer(text, lines)
        
        return {
            'vendor': vendor_info,
            'customer': customer_info,
            'confidence': self._calculate_confidence(vendor_info, customer_info),
            'found': bool(vendor_info.get('name'))
        }
    
    def _extract_vendor(self, top_lines: List[str]) -> Dict:
        """Extract vendor info from top of document"""
        vendor_info = {
            'name': None,
            'address': None,
            'tax_id': None,
            'contact': None
        }
        
        for i, line in enumerate(top_lines[:5]):
            line = line.strip()
            if not line or len(line) < 3:
                continue
            
            for suffix in self.company_suffixes:
                if suffix.lower() in line.lower():
                    vendor_info['name'] = self.clean_text(line)
                    
                    address_lines = []
                    for j in range(i + 1, min(i + 4, len(top_lines))):
                        addr_line = top_lines[j].strip()
                        if addr_line and len(addr_line) > 10:
                            if any(word in addr_line.lower() for word in ['street', 'road', 'avenue', 'singapore', 'malaysia']):
                                address_lines.append(addr_line)
                            elif re.search(r'\d{5,6}', addr_line):
                                address_lines.append(addr_line)
                    
                    if address_lines:
                        vendor_info['address'] = ' '.join(address_lines)
                    break
            
            if vendor_info['name']:
                break
        
        if not vendor_info['name']:
            for line in top_lines:
                line = line.strip()
                if line and len(line) > 5 and not any(kw in line.lower() for kw in ['invoice', 'bill', 'receipt', 'tax']):
                    vendor_info['name'] = self.clean_text(line)
                    break
        
        full_text = '\n'.join(top_lines)
        tax_id = self._extract_tax_id(full_text)
        if tax_id:
            vendor_info['tax_id'] = tax_id
        
        return vendor_info
    
    def _extract_customer(self, text: str, lines: List[str]) -> Dict:
        """Extract customer info"""
        customer_info = {
            'name': None,
            'address': None,
            'tax_id': None
        }
        
        text_lower = text.lower()
        
        for keyword in self.customer_keywords:
            keyword_pos = text_lower.find(keyword)
            if keyword_pos != -1:
                for i, line in enumerate(lines):
                    if keyword.lower() in line.lower():
                        if ':' in line:
                            parts = line.split(':', 1)
                            if len(parts) > 1:
                                customer_name = parts[1].strip()
                                if customer_name and len(customer_name) > 3:
                                    customer_info['name'] = self.clean_text(customer_name)
                        
                        if not customer_info['name'] and i + 1 < len(lines):
                            next_line = lines[i + 1].strip()
                            if next_line and len(next_line) > 3:
                                customer_info['name'] = self.clean_text(next_line)
                        break
                
                if customer_info['name']:
                    break
        
        return customer_info
    
    def _extract_tax_id(self, text: str) -> Optional[str]:
        """Extract tax ID / registration number"""
        result = self.find_pattern(text, self.tax_id_patterns)
        if result:
            tax_id, _ = result
            return tax_id
        return None
    
    def _calculate_confidence(self, vendor_info: Dict, customer_info: Dict) -> float:
        """Calculate extraction confidence"""
        score = 0.0
        
        if vendor_info.get('name'):
            score += 0.5
        if vendor_info.get('tax_id'):
            score += 0.2
        if customer_info.get('name'):
            score += 0.2
        if vendor_info.get('address'):
            score += 0.1
        
        return min(score, 1.0)


# Test function
if __name__ == "__main__":
    extractor = CounterpartyExtractor()
    
    test_text = """
    ABC Company Pte Ltd
    123 Business Street
    Singapore 123456
    GST Reg No: 201234567X
    
    INVOICE
    
    Bill To:
    XYZ Corporation Sdn Bhd
    """
    
    print("Testing Counterparty Extractor:")
    print("=" * 60)
    result = extractor.extract(test_text)
    print("\nVendor:")
    print(f"  Name: {result['vendor'].get('name')}")
    print(f"  Address: {result['vendor'].get('address')}")
    print(f"  Tax ID: {result['vendor'].get('tax_id')}")
    
    print("\nCustomer:")
    print(f"  Name: {result['customer'].get('name')}")
    print(f"  Address: {result['customer'].get('address')}")
    
    print(f"\nConfidence: {result.get('confidence'):.2f}")