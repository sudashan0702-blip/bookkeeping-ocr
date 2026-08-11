"""
Data Validator Module
Validates extracted invoice data against business rules
Location: src/validators/data_validator.py
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
import re


class DataValidator:
    """Validate extracted invoice data"""
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize validator with optional config
        
        Args:
            config: Validation configuration (optional)
                - max_amount: Maximum allowed amount
                - min_amount: Minimum allowed amount
                - date_range_years: How many years back to allow
                - required_fields: List of required field names
        """
        self.config = config or {}
        
        # Default configuration
        self.max_amount = self.config.get('max_amount', 1000000.0)  # $1M default
        self.min_amount = self.config.get('min_amount', 0.01)  # $0.01 default
        self.date_range_years = self.config.get('date_range_years', 10)
        self.required_fields = self.config.get('required_fields', [
            'transaction_number',
            'date',
            'total_amount',
            'currency',
            'vendor_name'
        ])
        
        # Validation results
        self.errors = []
        self.warnings = []
        self.info = []
    
    def validate(self, data: Dict) -> Dict:
        """
        Validate extracted invoice data
        
        Args:
            data: Extracted invoice data dictionary
            
        Returns:
            Dictionary with validation results:
                - is_valid: Boolean
                - errors: List of error messages (blocking)
                - warnings: List of warning messages (non-blocking)
                - info: List of info messages
                - validated_data: Cleaned/normalized data
        """
        # Reset validation results
        self.errors = []
        self.warnings = []
        self.info = []
        
        # Run all validations
        self._validate_required_fields(data)
        self._validate_transaction_number(data.get('transaction_number'))
        self._validate_date(data.get('date'), 'invoice_date')
        self._validate_date(data.get('due_date'), 'due_date', required=False)
        self._validate_amounts(data)
        self._validate_currency(data.get('currency'))
        self._validate_counterparty(data)
        self._validate_business_rules(data)
        
        # Compile results
        is_valid = len(self.errors) == 0
        
        return {
            'is_valid': is_valid,
            'errors': self.errors,
            'warnings': self.warnings,
            'info': self.info,
            'validated_data': data,
            'validation_summary': self._generate_summary()
        }
    
    def _validate_required_fields(self, data: Dict):
        """Check if required fields are present and not None"""
        for field in self.required_fields:
            if field not in data or data[field] is None:
                self.errors.append(f"Required field missing: {field}")
            elif isinstance(data[field], str) and not data[field].strip():
                self.errors.append(f"Required field is empty: {field}")
    
    def _validate_transaction_number(self, transaction_number: Optional[str]):
        """Validate invoice/transaction number format"""
        if not transaction_number:
            return  # Already caught by required fields check
        
        # Must be 3-30 characters
        if len(transaction_number) < 3:
            self.errors.append(f"Transaction number too short: {transaction_number}")
        elif len(transaction_number) > 30:
            self.errors.append(f"Transaction number too long: {transaction_number}")
        
        # Should contain at least one letter or number
        if not re.search(r'[A-Za-z0-9]', transaction_number):
            self.errors.append(f"Invalid transaction number format: {transaction_number}")
        
        # Check for suspicious patterns
        if transaction_number.lower() in ['test', 'sample', 'draft', 'xxx']:
            self.warnings.append(f"Suspicious transaction number: {transaction_number}")
    
    def _validate_date(self, date_str: Optional[str], field_name: str, required: bool = True):
        """Validate date format and range"""
        if not date_str:
            if required:
                return  # Already caught by required fields
            return
        
        # Parse date
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            self.errors.append(f"Invalid date format for {field_name}: {date_str} (expected YYYY-MM-DD)")
            return
        
        # Check if date is not in the future
        today = datetime.now()
        if date_obj > today + timedelta(days=1):  # Allow 1 day tolerance
            self.errors.append(f"{field_name} is in the future: {date_str}")
        
        # Check if date is not too old
        min_date = today - timedelta(days=365 * self.date_range_years)
        if date_obj < min_date:
            self.warnings.append(f"{field_name} is older than {self.date_range_years} years: {date_str}")
        
        # Info: Date is very recent (within 7 days)
        if (today - date_obj).days <= 7:
            self.info.append(f"{field_name} is recent (within 7 days)")
    
    def _validate_amounts(self, data: Dict):
        """Validate monetary amounts"""
        subtotal = data.get('subtotal')
        tax_amount = data.get('tax_amount')
        total_amount = data.get('total_amount')
        tax_rate = data.get('tax_rate')
        
        # Validate total amount (required)
        if total_amount is None:
            return  # Already caught by required fields
        
        # Check amount range
        if total_amount < self.min_amount:
            self.errors.append(f"Total amount too small: ${total_amount:.2f} (min: ${self.min_amount:.2f})")
        elif total_amount > self.max_amount:
            self.warnings.append(f"Total amount very large: ${total_amount:.2f} (max: ${self.max_amount:.2f})")
        
        # Check if amount is negative
        if total_amount < 0:
            self.errors.append(f"Total amount cannot be negative: ${total_amount:.2f}")
        
        # Validate subtotal + tax = total
        if subtotal is not None and tax_amount is not None:
            calculated_total = round(subtotal + tax_amount, 2)
            difference = abs(calculated_total - total_amount)
            tolerance = max(total_amount * 0.01, 0.05)  # 1% or $0.05
            
            if difference > tolerance:
                self.errors.append(
                    f"Amount mismatch: ${subtotal:.2f} + ${tax_amount:.2f} = "
                    f"${calculated_total:.2f} ≠ ${total_amount:.2f} (diff: ${difference:.2f})"
                )
        
        # Validate tax rate
        if tax_rate is not None:
            if tax_rate < 0 or tax_rate > 50:
                self.warnings.append(f"Unusual tax rate: {tax_rate}%")
            
            # Check if tax amount matches tax rate
            if subtotal is not None and tax_amount is not None:
                expected_tax = round(subtotal * (tax_rate / 100), 2)
                tax_diff = abs(expected_tax - tax_amount)
                if tax_diff > 0.10:  # 10 cent tolerance
                    self.warnings.append(
                        f"Tax calculation mismatch: {tax_rate}% of ${subtotal:.2f} = "
                        f"${expected_tax:.2f}, but got ${tax_amount:.2f}"
                    )
    
    def _validate_currency(self, currency: Optional[str]):
        """Validate currency code"""
        if not currency:
            return  # Required field check handles this
        
        valid_currencies = ['SGD', 'MYR', 'USD', 'EUR', 'GBP', 'AUD', 'JPY', 'CNY']
        
        if currency not in valid_currencies:
            self.warnings.append(f"Unusual currency: {currency}")
    
    def _validate_counterparty(self, data: Dict):
        """Validate vendor and customer information"""
        vendor_name = data.get('vendor_name')
        customer_name = data.get('customer_name')
        
        # Vendor name validation
        if vendor_name:
            if len(vendor_name) < 3:
                self.errors.append(f"Vendor name too short: {vendor_name}")
            
            # Check for suspicious patterns
            if re.match(r'^[A-Z0-9-]+$', vendor_name):
                self.warnings.append(f"Vendor name looks like ID, not company name: {vendor_name}")
        
        # Customer name validation
        if customer_name:
            if len(customer_name) < 3:
                self.warnings.append(f"Customer name too short: {customer_name}")
            
            # Check if customer name looks like an ID
            if re.match(r'^CUST-\d+$', customer_name):
                self.warnings.append(f"Customer name is ID, not company name: {customer_name}")
    
    def _validate_business_rules(self, data: Dict):
        """Validate business-specific rules"""
        date_str = data.get('date')
        due_date_str = data.get('due_date')
        
        # Validate due date is after invoice date
        if date_str and due_date_str:
            try:
                invoice_date = datetime.strptime(date_str, '%Y-%m-%d')
                due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
                
                if due_date < invoice_date:
                    self.errors.append(
                        f"Due date ({due_date_str}) is before invoice date ({date_str})"
                    )
                
                # Warn if payment terms are unusual
                days_diff = (due_date - invoice_date).days
                if days_diff > 90:
                    self.warnings.append(f"Unusual payment terms: {days_diff} days")
                elif days_diff == 0:
                    self.info.append("Payment due immediately (same day)")
                    
            except ValueError:
                pass  # Date validation errors already caught
        
        # Check extraction confidence
        confidence = data.get('overall_confidence', 0)
        if confidence < 0.7:
            self.warnings.append(f"Low extraction confidence: {confidence:.1%}")
        elif confidence < 0.85:
            self.info.append(f"Moderate extraction confidence: {confidence:.1%}")
    
    def _generate_summary(self) -> str:
        """Generate human-readable validation summary"""
        if not self.errors and not self.warnings:
            return "✅ All validations passed"
        
        summary_parts = []
        
        if self.errors:
            summary_parts.append(f"❌ {len(self.errors)} error(s)")
        
        if self.warnings:
            summary_parts.append(f"⚠️  {len(self.warnings)} warning(s)")
        
        if self.info:
            summary_parts.append(f"ℹ️  {len(self.info)} info message(s)")
        
        return " | ".join(summary_parts)


# Test the validator
if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("DATA VALIDATOR TEST")
    print("=" * 70)
    
    validator = DataValidator()
    
    # Test case 1: Valid invoice
    print("\n" + "-" * 70)
    print("TEST 1: Valid Invoice")
    print("-" * 70)
    
    valid_invoice = {
        'transaction_number': 'INV-2024-001',
        'date': '2024-11-14',
        'due_date': '2024-11-28',
        'subtotal': 290.0,
        'tax_amount': 26.1,
        'tax_rate': 9.0,
        'total_amount': 316.1,
        'currency': 'SGD',
        'vendor_name': 'ABC Company Pte Ltd',
        'customer_name': 'XYZ Corporation',
        'overall_confidence': 0.94
    }
    
    result = validator.validate(valid_invoice)
    
    print(f"\nValid: {result['is_valid']}")
    print(f"Summary: {result['validation_summary']}")
    
    if result['errors']:
        print("\n❌ Errors:")
        for error in result['errors']:
            print(f"  • {error}")
    
    if result['warnings']:
        print("\n⚠️  Warnings:")
        for warning in result['warnings']:
            print(f"  • {warning}")
    
    if result['info']:
        print("\nℹ️  Info:")
        for info in result['info']:
            print(f"  • {info}")
    
    # Test case 2: Invalid invoice
    print("\n" + "-" * 70)
    print("TEST 2: Invalid Invoice (Missing fields, bad amounts)")
    print("-" * 70)
    
    invalid_invoice = {
        'transaction_number': 'XX',  # Too short
        'date': '2025-12-31',  # Future date
        'subtotal': 100.0,
        'tax_amount': 10.0,
        'total_amount': 150.0,  # Doesn't match subtotal + tax
        'currency': 'SGD',
        'vendor_name': 'AB',  # Too short
        'overall_confidence': 0.65  # Low confidence
    }
    
    result = validator.validate(invalid_invoice)
    
    print(f"\nValid: {result['is_valid']}")
    print(f"Summary: {result['validation_summary']}")
    
    if result['errors']:
        print("\n❌ Errors:")
        for error in result['errors']:
            print(f"  • {error}")
    
    if result['warnings']:
        print("\n⚠️  Warnings:")
        for warning in result['warnings']:
            print(f"  • {warning}")
    
    print("\n" + "=" * 70)
    print("✅ DATA VALIDATOR TEST COMPLETE!")
    print("=" * 70)