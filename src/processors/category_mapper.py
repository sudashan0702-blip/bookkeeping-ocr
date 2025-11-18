"""
Category Mapper Module
Maps invoices to accounting categories using Chart of Accounts
Location: src/processors/category_mapper.py
"""

import sys
import os
from typing import Dict, List, Optional, Tuple
import re
import json
from pathlib import Path

# Add config to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from config.chart_of_accounts import (
    CHART_OF_ACCOUNTS, 
    CATEGORY_KEYWORDS,
    get_account,
    get_expense_accounts,
    get_revenue_accounts
)


class CategoryMapper:
    """
    Maps transactions to accounting categories
    """
    
    def __init__(self, vendor_db_path: Optional[str] = None):
        """
        Initialize category mapper
        
        Args:
            vendor_db_path: Path to vendor database JSON (optional)
        """
        self.chart = CHART_OF_ACCOUNTS
        self.keywords = CATEGORY_KEYWORDS
        
        # Load or initialize vendor database
        self.vendor_db_path = vendor_db_path or 'config/vendor_mappings.json'
        self.vendor_mappings = self._load_vendor_db()
    
    def categorize(self, 
                   extracted_data: Dict, 
                   classification: Dict,
                   ocr_text: str = "") -> Dict:
        """
        Categorize a transaction
        
        Args:
            extracted_data: Extracted invoice data
            classification: AP/AR classification result
            ocr_text: Full OCR text for description analysis
            
        Returns:
            Dictionary with:
                - category_code: Account code (e.g., '6100')
                - category_name: Account name (e.g., 'Office Supplies')
                - confidence: 0.0 to 1.0
                - reasoning: List of factors
                - suggestions: Alternative categories
        """
        ap_or_ar = classification.get('classification', 'AP')
        vendor_name = extracted_data.get('vendor_name', '').lower()
        customer_name = extracted_data.get('customer_name', '').lower()
        
        # Determine which accounts to use
        if ap_or_ar == 'AP':
            # For AP, we're the customer - categorize as expense
            available_accounts = get_expense_accounts()
            counterparty = vendor_name
        else:
            # For AR, we're the vendor - categorize as revenue
            available_accounts = get_revenue_accounts()
            counterparty = customer_name
        
        # Method 1: Check vendor database (highest confidence)
        vendor_match = self._match_vendor_database(counterparty, ap_or_ar)
        
        # Method 2: Keyword matching from description/OCR text
        keyword_matches = self._match_keywords(ocr_text, counterparty, available_accounts)
        
        # Method 3: Fuzzy matching on vendor name patterns
        pattern_matches = self._match_patterns(counterparty, available_accounts)
        
        # Combine results with weighted scoring
        final_category = self._select_best_category(
            vendor_match,
            keyword_matches,
            pattern_matches,
            available_accounts
        )
        
        return final_category
    
    def _load_vendor_db(self) -> Dict:
        """Load vendor database from JSON file"""
        db_path = Path(self.vendor_db_path)
        
        if db_path.exists():
            try:
                with open(db_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Warning: Could not load vendor database: {e}")
        
        # Return empty database
        return {}
    
    def _save_vendor_db(self):
        """Save vendor database to JSON file"""
        db_path = Path(self.vendor_db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(db_path, 'w', encoding='utf-8') as f:
                json.dump(self.vendor_mappings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Warning: Could not save vendor database: {e}")
    
    def _match_vendor_database(self, vendor: str, ap_or_ar: str) -> Dict:
        """Check if vendor is in database"""
        vendor_key = f"{vendor}_{ap_or_ar}".lower()
        
        if vendor_key in self.vendor_mappings:
            mapping = self.vendor_mappings[vendor_key]
            return {
                'category_code': mapping['category_code'],
                'confidence': 0.95,  # Very high confidence for known vendors
                'source': 'vendor_database',
                'reasoning': f"Known vendor: {vendor}"
            }
        
        return {'confidence': 0.0}
    
    def _match_keywords(self, 
                       text: str, 
                       vendor: str,
                       available_accounts: Dict) -> List[Dict]:
        """Match keywords from text and vendor name"""
        text_lower = (text + " " + vendor).lower()
        matches = []
        
        for code, keyword_data in self.keywords.items():
            # Skip if not in available accounts
            if code not in available_accounts:
                continue
            
            score = 0.0
            matched_keywords = []
            
            # Check keywords
            for keyword in keyword_data.get('keywords', []):
                if keyword.lower() in text_lower:
                    score += 1.0
                    matched_keywords.append(keyword)
            
            # Check known vendors for this category
            for known_vendor in keyword_data.get('vendors', []):
                if known_vendor.lower() in vendor:
                    score += 2.0  # Vendor match is stronger
                    matched_keywords.append(f"vendor:{known_vendor}")
            
            if score > 0:
                # Normalize confidence (cap at 1.0)
                confidence = min(score * 0.2, 0.9)  # Max 0.9 for keyword matching
                
                matches.append({
                    'category_code': code,
                    'confidence': confidence,
                    'source': 'keyword_matching',
                    'reasoning': f"Matched: {', '.join(matched_keywords[:3])}"
                })
        
        # Sort by confidence
        matches.sort(key=lambda x: x['confidence'], reverse=True)
        return matches
    
    def _match_patterns(self, vendor: str, available_accounts: Dict) -> List[Dict]:
        """Fuzzy pattern matching on vendor names"""
        matches = []
        
        # Pattern: Company name contains category indicator
        patterns = {
            '6210': ['accounting', 'accountant', 'cpa', 'tax'],
            '6220': ['law', 'legal', 'attorney', 'advocate'],
            '6300': ['power', 'electric', 'utility', 'water'],
            '6330': ['telecom', 'telco', 'network', 'mobile'],
            '6500': ['insurance', 'assurance'],
            '6710': ['software', 'tech', 'digital', 'cloud'],
            '6800': ['marketing', 'media', 'creative', 'design'],
        }
        
        for code, pattern_list in patterns.items():
            if code not in available_accounts:
                continue
            
            for pattern in pattern_list:
                if pattern in vendor.lower():
                    matches.append({
                        'category_code': code,
                        'confidence': 0.7,
                        'source': 'pattern_matching',
                        'reasoning': f"Vendor name contains '{pattern}'"
                    })
                    break
        
        return matches
    
    def _select_best_category(self,
                             vendor_match: Dict,
                             keyword_matches: List[Dict],
                             pattern_matches: List[Dict],
                             available_accounts: Dict) -> Dict:
        """Select best category from all matching methods"""
        
        # Priority 1: Vendor database (if found)
        if vendor_match.get('confidence', 0) > 0.5:
            category_code = vendor_match['category_code']
            account = get_account(category_code)
            
            return {
                'category_code': category_code,
                'category_name': account['name'],
                'confidence': vendor_match['confidence'],
                'method': 'vendor_database',
                'reasoning': [vendor_match['reasoning']],
                'suggestions': self._get_suggestions(keyword_matches, pattern_matches)
            }
        
        # Priority 2: Strong keyword match (>0.6 confidence)
        if keyword_matches and keyword_matches[0]['confidence'] > 0.6:
            best = keyword_matches[0]
            category_code = best['category_code']
            account = get_account(category_code)
            
            return {
                'category_code': category_code,
                'category_name': account['name'],
                'confidence': best['confidence'],
                'method': 'keyword_matching',
                'reasoning': [best['reasoning']],
                'suggestions': self._get_suggestions(keyword_matches[1:], pattern_matches)
            }
        
        # Priority 3: Pattern match + weak keyword match
        all_matches = keyword_matches + pattern_matches
        if all_matches:
            # Group by category and sum scores
            category_scores = {}
            for match in all_matches:
                code = match['category_code']
                if code not in category_scores:
                    category_scores[code] = {
                        'score': 0.0,
                        'reasons': []
                    }
                category_scores[code]['score'] += match['confidence']
                category_scores[code]['reasons'].append(match['reasoning'])
            
            # Get best
            best_code = max(category_scores.items(), key=lambda x: x[1]['score'])[0]
            best_data = category_scores[best_code]
            account = get_account(best_code)
            
            confidence = min(best_data['score'], 0.85)  # Cap at 0.85 for combined
            
            return {
                'category_code': best_code,
                'category_name': account['name'],
                'confidence': confidence,
                'method': 'combined_matching',
                'reasoning': best_data['reasons'],
                'suggestions': self._get_suggestions(all_matches, [])
            }
        
        # Priority 4: Default to general category
        if 'Expense' in str(available_accounts.values()):
            # AP - default to general expenses
            default_code = '6000'
        else:
            # AR - default to service revenue
            default_code = '4100'
        
        account = get_account(default_code)
        
        return {
            'category_code': default_code,
            'category_name': account['name'],
            'confidence': 0.3,
            'method': 'default',
            'reasoning': ['No specific category match found - using default'],
            'suggestions': []
        }
    
    def _get_suggestions(self, matches1: List[Dict], matches2: List[Dict]) -> List[Dict]:
        """Get alternative category suggestions"""
        all_matches = matches1 + matches2
        
        # Deduplicate and get top 3
        seen_codes = set()
        suggestions = []
        
        for match in all_matches:
            code = match['category_code']
            if code not in seen_codes:
                account = get_account(code)
                suggestions.append({
                    'category_code': code,
                    'category_name': account['name'],
                    'confidence': match['confidence']
                })
                seen_codes.add(code)
            
            if len(suggestions) >= 3:
                break
        
        return suggestions
    
    def learn_from_transaction(self, 
                               vendor: str,
                               ap_or_ar: str,
                               category_code: str):
        """
        Learn vendor-category mapping from confirmed transaction
        
        Args:
            vendor: Vendor name
            ap_or_ar: 'AP' or 'AR'
            category_code: Confirmed category code
        """
        vendor_key = f"{vendor}_{ap_or_ar}".lower()
        
        self.vendor_mappings[vendor_key] = {
            'category_code': category_code,
            'vendor_name': vendor,
            'ap_or_ar': ap_or_ar,
            'learned': True
        }
        
        self._save_vendor_db()
    
    def get_category_report(self, result: Dict) -> str:
        """Generate human-readable categorization report"""
        lines = []
        lines.append("=" * 70)
        lines.append("CATEGORY MAPPING REPORT")
        lines.append("=" * 70)
        
        lines.append(f"\n📁 Suggested Category:")
        lines.append(f"   Code: {result['category_code']}")
        lines.append(f"   Name: {result['category_name']}")
        lines.append(f"   Confidence: {result['confidence']:.1%}")
        lines.append(f"   Method: {result['method']}")
        
        if result['confidence'] >= 0.8:
            lines.append(f"   Status: ✅ High Confidence")
        elif result['confidence'] >= 0.6:
            lines.append(f"   Status: ⚠️  Medium Confidence")
        else:
            lines.append(f"   Status: ⚠️  Low Confidence - Review Recommended")
        
        if result['reasoning']:
            lines.append(f"\n💡 Reasoning:")
            for reason in result['reasoning']:
                lines.append(f"   • {reason}")
        
        if result.get('suggestions'):
            lines.append(f"\n🔄 Alternative Suggestions:")
            for sugg in result['suggestions']:
                lines.append(f"   • {sugg['category_code']}: {sugg['category_name']} "
                           f"({sugg['confidence']:.1%})")
        
        lines.append("\n" + "=" * 70)
        
        return '\n'.join(lines)


# Test the mapper
if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("CATEGORY MAPPER TEST")
    print("=" * 70)
    
    mapper = CategoryMapper()
    
    # Test Case 1: AP - Office Supplies
    print("\n" + "-" * 70)
    print("TEST 1: AP Invoice - Office Supplies")
    print("-" * 70)
    
    extracted_data = {
        'vendor_name': 'ABC Stationery Supplies Pte Ltd',
        'customer_name': 'My Company',
        'total_amount': 150.00
    }
    
    classification = {
        'classification': 'AP',
        'confidence': 0.9
    }
    
    ocr_text = """
    ABC Stationery Supplies Pte Ltd
    Invoice for office supplies
    - Printer paper
    - Pens and pencils
    - Folders and binders
    """
    
    result = mapper.categorize(extracted_data, classification, ocr_text)
    print(mapper.get_category_report(result))
    
    # Test Case 2: AP - Professional Services
    print("\n" + "-" * 70)
    print("TEST 2: AP Invoice - Professional Services (Accounting)")
    print("-" * 70)
    
    extracted_data2 = {
        'vendor_name': 'Smith & Associates Accounting Firm',
        'customer_name': 'My Company',
        'total_amount': 2000.00
    }
    
    ocr_text2 = """
    Smith & Associates Accounting Firm
    Professional Services Invoice
    Accounting and tax preparation services
    """
    
    result2 = mapper.categorize(extracted_data2, classification, ocr_text2)
    print(mapper.get_category_report(result2))
    
    # Test Case 3: AR - Service Revenue
    print("\n" + "-" * 70)
    print("TEST 3: AR Invoice - Service Revenue")
    print("-" * 70)
    
    extracted_data3 = {
        'vendor_name': 'My Company Pte Ltd',
        'customer_name': 'Client XYZ Corporation',
        'total_amount': 5000.00
    }
    
    classification3 = {
        'classification': 'AR',
        'confidence': 0.9
    }
    
    ocr_text3 = """
    My Company Pte Ltd
    Services rendered to Client XYZ
    Consulting services for Q4 2024
    """
    
    result3 = mapper.categorize(extracted_data3, classification3, ocr_text3)
    print(mapper.get_category_report(result3))
    
    print("\n" + "=" * 70)
    print("✅ CATEGORY MAPPER TEST COMPLETE!")
    print("=" * 70)