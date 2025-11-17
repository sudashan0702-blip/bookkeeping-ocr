"""
Counterparty Extractor - Fixed Version with Customer ID skip
Location: src/extractors/counterparty_extractor.py
"""

from typing import Dict, List, Optional
import re
from .base_extractor import BaseExtractor


class CounterpartyExtractor(BaseExtractor):
    """Extract vendor and customer with improved section detection"""
    
    def __init__(self):
        super().__init__()
        
        self.company_suffixes = [
            'Pte Ltd', 'Pte. Ltd.', 'Private Limited',
            'Sdn Bhd', 'Sdn. Bhd.', 'Sendirian Berhad',
            'Berhad', 'Bhd', 'Limited', 'Ltd',
            'Corporation', 'Corp', 'Incorporated', 'Inc',
            'LLP', 'LP', 'LLC', 'Co.', 'Company'
        ]
        
        self.tax_id_patterns = [
            r'(?i)(?:GST|Tax)\s*(?:Reg\.?|Registration)?\s*(?:No\.?|Number)?\s*:?\s*([A-Z0-9\-]{8,})',
            r'(?i)UEN\s*:?\s*([A-Z0-9]{9,10})',
            r'(?i)ROC\s*(?:No\.?|Number)?\s*:?\s*([A-Z0-9\-]{8,})',
        ]
        
        # Skip patterns (things that look like companies but aren't)
        self.skip_patterns = [
            r'(?i)customer\s*id',
            r'(?i)cust[-\s]*\d+',
            r'(?i)account\s*(?:no|number)',
        ]
    
    def extract(self, text: str, ocr_data: Dict = None) -> Dict:
        """Extract vendor and customer information"""
        lines = text.split('\n')
        
        # Split into sections
        header_section, bill_to_section = self._split_sections(text, lines)
        
        # Extract vendor from header
        vendor_info = self._extract_vendor(header_section)
        
        # Extract customer from BILL TO section
        customer_info = self._extract_customer(bill_to_section)
        
        return {
            'vendor': vendor_info,
            'customer': customer_info,
            'confidence': self._calculate_confidence(vendor_info, customer_info),
            'found': bool(vendor_info.get('name'))
        }
    
    def _split_sections(self, text: str, lines: List[str]) -> tuple:
        """Split text into header and BILL TO sections"""
        text_lower = text.lower()
        
        # Find BILL TO marker
        bill_to_pos = -1
        for marker in ['bill to:', 'bill to', 'billed to:', 'customer:']:
            pos = text_lower.find(marker)
            if pos != -1:
                bill_to_pos = pos
                break
        
        if bill_to_pos == -1:
            return text[:500], ""
        
        header = text[:bill_to_pos]
        bill_to = text[bill_to_pos:]
        
        return header, bill_to
    
    def _extract_vendor(self, header_text: str) -> Dict:
        """Extract vendor from header section"""
        vendor_info = {
            'name': None,
            'address': None,
            'tax_id': None
        }
        
        lines = [l.strip() for l in header_text.split('\n') if l.strip()]
        
        # Look for company name in first 8 lines
        for i, line in enumerate(lines[:8]):
            # Skip invoice-related lines
            if any(word in line.lower() for word in ['invoice', 'receipt', 'bill', 'tax invoice']):
                continue
            
            # Check for company suffix
            for suffix in self.company_suffixes:
                if suffix.lower() in line.lower():
                    vendor_info['name'] = self.clean_text(line)
                    
                    # Get address from next 2-3 lines
                    address_lines = []
                    for j in range(i + 1, min(i + 4, len(lines))):
                        addr_line = lines[j]
                        if any(word in addr_line.lower() for word in ['invoice', 'date', 'no.', 'customer']):
                            break
                        if len(addr_line) > 10:
                            address_lines.append(addr_line)
                    
                    if address_lines:
                        vendor_info['address'] = ' '.join(address_lines)
                    break
            
            if vendor_info['name']:
                break
        
        # If no company name found, use first substantial line
        if not vendor_info['name']:
            for line in lines[:5]:
                if len(line) > 5 and not any(word in line.lower() for word in ['invoice', 'receipt', 'tax']):
                    vendor_info['name'] = self.clean_text(line)
                    break
        
        # Extract tax ID
        tax_id = self._extract_tax_id(header_text)
        if tax_id:
            vendor_info['tax_id'] = tax_id
        
        return vendor_info
    
    def _extract_customer(self, bill_to_text: str) -> Dict:
        """Extract customer from BILL TO section"""
        customer_info = {
            'name': None,
            'address': None
        }
        
        if not bill_to_text:
            return customer_info
        
        lines = [l.strip() for l in bill_to_text.split('\n') if l.strip()]
        
        # Skip the "BILL TO:" line itself
        start_idx = 0
        for i, line in enumerate(lines):
            if 'bill to' in line.lower() or 'customer' in line.lower():
                start_idx = i + 1
                break
        
        # Look for company name
        for i in range(start_idx, min(start_idx + 5, len(lines))):
            if i >= len(lines):
                break
            
            line = lines[i]
            
            # Skip if matches skip patterns (Customer ID, etc.)
            if any(re.search(pattern, line) for pattern in self.skip_patterns):
                continue
            
            # Skip very short lines
            if len(line) < 5:
                continue
            
            # Skip lines that look like labels
            if line.endswith(':'):
                continue
            
            # This should be the customer name
            customer_info['name'] = self.clean_text(line)
            
            # Get address from next lines
            address_lines = []
            for j in range(i + 1, min(i + 4, len(lines))):
                addr_line = lines[j]
                if any(word in addr_line.lower() for word in ['description', 'qty', 'price', 'amount']):
                    break
                if len(addr_line) > 10:
                    address_lines.append(addr_line)
            
            if address_lines:
                customer_info['address'] = ' '.join(address_lines)
            break
        
        return customer_info
    
    def _extract_tax_id(self, text: str) -> Optional[str]:
        """Extract tax ID"""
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