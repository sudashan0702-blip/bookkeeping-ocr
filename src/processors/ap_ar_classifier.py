"""
AP/AR Classifier Module
Classifies invoices as Accounts Payable (AP) or Accounts Receivable (AR)
Location: src/processors/ap_ar_classifier.py
"""

from typing import Dict, List, Optional
import re


class APARClassifier:
    """
    Classify invoices as AP (money you owe) or AR (money owed to you)
    """
    
    def __init__(self):
        """Initialize classifier with keyword dictionaries"""
        
        # AP Keywords (You are the CUSTOMER - you owe money)
        self.ap_keywords = {
            # Document types that indicate you're buying (STRONG signals)
            'document_type_strong': [
                'purchase order', 'po number', 'supplier invoice',
                'vendor invoice', 'purchase invoice'
            ],
            
            # Action words indicating you're buying (STRONG signals)
            'action_verbs_strong': [
                'please pay', 'payment due', 'amount due to us',
                'remit payment to', 'pay to the order of'
            ],
            
            # Weaker signals that need context
            'payment_terms_weak': [
                'payment terms:', 'net 30', 'net 60', 'due date:'
            ]
        }
        
        # AR Keywords (You are the VENDOR - you're owed money)
        self.ar_keywords = {
            # Document types you issue (STRONG signals)
            'document_type_strong': [
                'sales invoice', 'tax invoice', 'proforma invoice',
                'commercial invoice', 'service invoice'
            ],
            
            # Banking/payment to YOU (STRONG signals)
            'banking_strong': [
                'bank details', 'account name:', 'account no:',
                'payment information', 'our account'
            ],
            
            # Customer service language (STRONG signals)
            'service_language': [
                'thank you for your business', 'we appreciate your business',
                'pleasure doing business', 'valued customer'
            ]
        }
        
        # Company name patterns that indicate YOUR company
        # These should be configurable per user
        self.user_company_keywords = [
            'abc company',  # Example - should be customized
            'your company name here'
        ]
    
    def classify(self, extracted_data: Dict, ocr_text: str = "") -> Dict:
        """
        Classify invoice as AP or AR
        
        Args:
            extracted_data: Dictionary with extracted invoice fields
            ocr_text: Full OCR text (optional, for additional analysis)
            
        Returns:
            Dictionary with:
                - classification: 'AP' or 'AR'
                - confidence: 0.0 to 1.0
                - reasoning: List of factors that influenced decision
                - ap_score: AP probability score
                - ar_score: AR probability score
        """
        ap_score = 0.0
        ar_score = 0.0
        reasoning = []
        
        # Combine all text for analysis
        full_text = self._prepare_text(extracted_data, ocr_text)
        
        # Factor 1: Analyze document position (vendor vs customer)
        position_result = self._analyze_position(extracted_data, full_text)
        ap_score += position_result['ap_score']
        ar_score += position_result['ar_score']
        reasoning.extend(position_result['reasoning'])
        
        # Factor 2: Keyword analysis
        keyword_result = self._analyze_keywords(full_text)
        ap_score += keyword_result['ap_score']
        ar_score += keyword_result['ar_score']
        reasoning.extend(keyword_result['reasoning'])
        
        # Factor 3: Document type analysis
        doc_type_result = self._analyze_document_type(full_text)
        ap_score += doc_type_result['ap_score']
        ar_score += doc_type_result['ar_score']
        reasoning.extend(doc_type_result['reasoning'])
        
        # Factor 4: Company name matching (if configured)
        company_result = self._analyze_company_names(extracted_data, full_text)
        ap_score += company_result['ap_score']
        ar_score += company_result['ar_score']
        reasoning.extend(company_result['reasoning'])
        
        # Normalize scores
        total_score = ap_score + ar_score
        if total_score > 0:
            ap_prob = ap_score / total_score
            ar_prob = ar_score / total_score
        else:
            # No clear indicators - default to AP (more common)
            ap_prob = 0.6
            ar_prob = 0.4
            reasoning.append("No clear indicators found, defaulting to AP")
        
        # Determine classification
        if ap_prob > ar_prob:
            classification = 'AP'
            confidence = ap_prob
        else:
            classification = 'AR'
            confidence = ar_prob
        
        # Adjust confidence based on strength of signal
        if abs(ap_prob - ar_prob) < 0.2:
            # Very close scores - lower confidence
            confidence = 0.5 + (abs(ap_prob - ar_prob) / 2)
            reasoning.append(f"Close scores - lower confidence (AP: {ap_prob:.2f}, AR: {ar_prob:.2f})")
        
        return {
            'classification': classification,
            'confidence': confidence,
            'ap_score': ap_prob,
            'ar_score': ar_prob,
            'reasoning': reasoning,
            'is_confident': confidence > 0.75
        }
    
    def _prepare_text(self, extracted_data: Dict, ocr_text: str) -> str:
        """Combine extracted data and OCR text for analysis"""
        text_parts = [ocr_text.lower()]
        
        # Add extracted fields
        if extracted_data.get('vendor_name'):
            text_parts.append(f"vendor: {extracted_data['vendor_name'].lower()}")
        if extracted_data.get('customer_name'):
            text_parts.append(f"customer: {extracted_data['customer_name'].lower()}")
        
        return ' '.join(text_parts)
    
    def _analyze_position(self, extracted_data: Dict, full_text: str) -> Dict:
        """
        Analyze document position: Are you the vendor or customer?
        Key insight: In AP, you're the customer. In AR, you're the vendor.
        """
        ap_score = 0.0
        ar_score = 0.0
        reasoning = []
        
        vendor_name = extracted_data.get('vendor_name', '').lower()
        customer_name = extracted_data.get('customer_name', '').lower()
        
        # Check if YOUR company is the vendor (AR) or customer (AP)
        for your_company in self.user_company_keywords:
            your_company = your_company.lower()
            
            if your_company in vendor_name:
                ar_score += 3.0
                reasoning.append(f"✓ Your company ({your_company}) is the VENDOR → AR")
                break
            elif your_company in customer_name:
                ap_score += 3.0
                reasoning.append(f"✓ Your company ({your_company}) is the CUSTOMER → AP")
                break
        
        # Look for "Bill To" position
        if 'bill to:' in full_text:
            # Text after "bill to:" usually contains customer name
            bill_to_section = full_text.split('bill to:')[1][:100]
            
            for your_company in self.user_company_keywords:
                if your_company.lower() in bill_to_section:
                    ap_score += 2.0
                    reasoning.append("✓ Your company appears in 'Bill To' section → AP")
                    break
        
        return {
            'ap_score': ap_score,
            'ar_score': ar_score,
            'reasoning': reasoning
        }
    
    def _analyze_keywords(self, full_text: str) -> Dict:
        """Analyze presence of AP/AR keywords"""
        ap_score = 0.0
        ar_score = 0.0
        reasoning = []
        
        # Check AP keywords
        ap_found = []
        for category, keywords in self.ap_keywords.items():
            for keyword in keywords:
                if keyword.lower() in full_text:
                    ap_found.append(keyword)
        
        # Check AR keywords
        ar_found = []
        for category, keywords in self.ar_keywords.items():
            for keyword in keywords:
                if keyword.lower() in full_text:
                    ar_found.append(keyword)
        
        # Score based on keyword counts
        if ap_found:
            ap_score += min(len(ap_found) * 0.5, 3.0)
            reasoning.append(f"✓ Found {len(ap_found)} AP keyword(s): {', '.join(ap_found[:3])}")
        
        if ar_found:
            ar_score += min(len(ar_found) * 0.5, 3.0)
            reasoning.append(f"✓ Found {len(ar_found)} AR keyword(s): {', '.join(ar_found[:3])}")
        
        return {
            'ap_score': ap_score,
            'ar_score': ar_score,
            'reasoning': reasoning
        }
    
    def _analyze_document_type(self, full_text: str) -> Dict:
        """Analyze document type indicators"""
        ap_score = 0.0
        ar_score = 0.0
        reasoning = []
        
        # Strong AP indicators
        if any(word in full_text for word in ['purchase order', 'po #', 'supplier invoice']):
            ap_score += 2.0
            reasoning.append("✓ Document type indicates purchase → AP")
        
        # Strong AR indicators
        if any(word in full_text for word in ['sales invoice', 'our invoice', 'proforma']):
            ar_score += 2.0
            reasoning.append("✓ Document type indicates sale → AR")
        
        # Generic "invoice" - look at context
        if 'invoice' in full_text and 'tax invoice' not in full_text:
            # Check for payment instructions (AP indicator)
            if any(word in full_text for word in ['please pay', 'payment due', 'remit to']):
                ap_score += 1.0
                reasoning.append("✓ Invoice with payment instructions → likely AP")
            # Check for thank you message (AR indicator)
            elif 'thank you' in full_text:
                ar_score += 1.0
                reasoning.append("✓ Invoice with thank you message → likely AR")
        
        return {
            'ap_score': ap_score,
            'ar_score': ar_score,
            'reasoning': reasoning
        }
    
    def _analyze_company_names(self, extracted_data: Dict, full_text: str) -> Dict:
        """Analyze company name patterns"""
        ap_score = 0.0
        ar_score = 0.0
        reasoning = []
        
        vendor_name = extracted_data.get('vendor_name', '').lower()
        customer_name = extracted_data.get('customer_name', '').lower()
        
        # If vendor name contains typical customer indicators
        if any(word in vendor_name for word in ['customer', 'client', 'buyer']):
            ap_score += 1.0
            reasoning.append("✓ Vendor name contains customer indicators → AP")
        
        # If customer name contains typical vendor indicators
        if any(word in customer_name for word in ['supplier', 'vendor', 'provider']):
            ar_score += 1.0
            reasoning.append("✓ Customer name contains supplier indicators → AR")
        
        return {
            'ap_score': ap_score,
            'ar_score': ar_score,
            'reasoning': reasoning
        }
    
    def configure_company_names(self, company_names: List[str]):
        """
        Configure your company names for better classification
        
        Args:
            company_names: List of your company names/variations
                Example: ['ABC Company', 'ABC Co', 'ABC Pte Ltd']
        """
        self.user_company_keywords = [name.lower() for name in company_names]
    
    def get_classification_report(self, result: Dict) -> str:
        """Generate human-readable classification report"""
        lines = []
        lines.append("=" * 70)
        lines.append("AP/AR CLASSIFICATION REPORT")
        lines.append("=" * 70)
        
        classification = result['classification']
        confidence = result['confidence']
        
        lines.append(f"\n📊 Classification: {classification}")
        lines.append(f"   Confidence: {confidence:.1%}")
        
        if result['is_confident']:
            lines.append(f"   Status: ✅ High Confidence")
        else:
            lines.append(f"   Status: ⚠️  Low Confidence - Manual Review Recommended")
        
        lines.append(f"\n📈 Scores:")
        lines.append(f"   AP (Accounts Payable):    {result['ap_score']:.1%}")
        lines.append(f"   AR (Accounts Receivable): {result['ar_score']:.1%}")
        
        if result['reasoning']:
            lines.append(f"\n💡 Reasoning:")
            for reason in result['reasoning']:
                lines.append(f"   {reason}")
        
        lines.append("\n" + "=" * 70)
        
        return '\n'.join(lines)


# Test the classifier
if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("AP/AR CLASSIFIER TEST")
    print("=" * 70)
    
    classifier = APARClassifier()
    
    # Configure your company name
    classifier.configure_company_names(['ABC Company', 'ABC Co Pte Ltd'])
    
    # Test Case 1: AP Invoice (You're buying from XYZ)
    print("\n" + "-" * 70)
    print("TEST 1: AP Invoice (Purchase from Vendor)")
    print("-" * 70)
    
    ap_invoice = {
        'vendor_name': 'XYZ Supplier Pte Ltd',
        'customer_name': 'ABC Company Pte Ltd',  # Your company
        'transaction_number': 'INV-2024-001',
        'total_amount': 1000.00
    }
    
    ocr_text_ap = """
    INVOICE
    XYZ Supplier Pte Ltd
    Tax Invoice
    
    BILL TO:
    ABC Company Pte Ltd
    123 Business Road
    
    Items supplied:
    - Office Supplies
    
    Please pay within 30 days
    Payment Terms: Net 30
    """
    
    result = classifier.classify(ap_invoice, ocr_text_ap)
    print(classifier.get_classification_report(result))
    
    # Test Case 2: AR Invoice (You're selling to Customer)
    print("\n" + "-" * 70)
    print("TEST 2: AR Invoice (Sale to Customer)")
    print("-" * 70)
    
    ar_invoice = {
        'vendor_name': 'ABC Company Pte Ltd',  # Your company
        'customer_name': 'XYZ Corporation',
        'transaction_number': 'SI-2024-001',
        'total_amount': 5000.00
    }
    
    ocr_text_ar = """
    SALES INVOICE
    ABC Company Pte Ltd
    Our Tax Invoice
    
    BILL TO:
    XYZ Corporation
    456 Client Street
    
    Services rendered:
    - Consulting Services
    
    Thank you for your business!
    Payment Information: Pay to our account
    """
    
    result = classifier.classify(ar_invoice, ocr_text_ar)
    print(classifier.get_classification_report(result))
    
    # Test Case 3: Ambiguous Invoice
    print("\n" + "-" * 70)
    print("TEST 3: Ambiguous Invoice (Limited Information)")
    print("-" * 70)
    
    ambiguous_invoice = {
        'vendor_name': 'Some Company Ltd',
        'customer_name': 'Another Company Ltd',
        'transaction_number': 'DOC-001',
        'total_amount': 500.00
    }
    
    ocr_text_ambiguous = """
    INVOICE
    Some Company Ltd
    
    Amount Due: $500.00
    """
    
    result = classifier.classify(ambiguous_invoice, ocr_text_ambiguous)
    print(classifier.get_classification_report(result))
    
    print("\n" + "=" * 70)
    print("✅ AP/AR CLASSIFIER TEST COMPLETE!")
    print("=" * 70)