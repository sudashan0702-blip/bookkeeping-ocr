"""
Chart of Accounts Configuration
Defines account codes and categories for expense/revenue classification
Location: config/chart_of_accounts.py
"""

# Standard Chart of Accounts for Small Business
# Based on common accounting practices (Singapore/Malaysia context)

CHART_OF_ACCOUNTS = {
    # ASSETS (1000-1999)
    '1000': {'name': 'Cash', 'type': 'Asset', 'category': 'Current Assets'},
    '1100': {'name': 'Bank Account', 'type': 'Asset', 'category': 'Current Assets'},
    '1200': {'name': 'Accounts Receivable', 'type': 'Asset', 'category': 'Current Assets'},
    
    # LIABILITIES (2000-2999)
    '2000': {'name': 'Accounts Payable', 'type': 'Liability', 'category': 'Current Liabilities'},
    '2100': {'name': 'GST Payable', 'type': 'Liability', 'category': 'Current Liabilities'},
    
    # EQUITY (3000-3999)
    '3000': {'name': 'Owner Equity', 'type': 'Equity', 'category': 'Equity'},
    
    # REVENUE (4000-4999) - AR transactions
    '4000': {'name': 'Sales Revenue', 'type': 'Revenue', 'category': 'Operating Revenue'},
    '4100': {'name': 'Service Revenue', 'type': 'Revenue', 'category': 'Operating Revenue'},
    '4200': {'name': 'Consulting Revenue', 'type': 'Revenue', 'category': 'Operating Revenue'},
    '4900': {'name': 'Other Income', 'type': 'Revenue', 'category': 'Other Revenue'},
    
    # COST OF GOODS SOLD (5000-5999)
    '5000': {'name': 'Cost of Goods Sold', 'type': 'Expense', 'category': 'COGS'},
    '5100': {'name': 'Purchases', 'type': 'Expense', 'category': 'COGS'},
    
    # OPERATING EXPENSES (6000-6999) - AP transactions
    '6000': {'name': 'General Expenses', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6100': {'name': 'Office Supplies', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6110': {'name': 'Stationery', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6120': {'name': 'Printer Supplies', 'type': 'Expense', 'category': 'Operating Expenses'},
    
    '6200': {'name': 'Professional Services', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6210': {'name': 'Accounting Fees', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6220': {'name': 'Legal Fees', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6230': {'name': 'Consulting Fees', 'type': 'Expense', 'category': 'Operating Expenses'},
    
    '6300': {'name': 'Utilities', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6310': {'name': 'Electricity', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6320': {'name': 'Water', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6330': {'name': 'Internet & Phone', 'type': 'Expense', 'category': 'Operating Expenses'},
    
    '6400': {'name': 'Rent', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6410': {'name': 'Office Rent', 'type': 'Expense', 'category': 'Operating Expenses'},
    
    '6500': {'name': 'Insurance', 'type': 'Expense', 'category': 'Operating Expenses'},
    
    '6600': {'name': 'Travel & Entertainment', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6610': {'name': 'Travel Expenses', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6620': {'name': 'Meals & Entertainment', 'type': 'Expense', 'category': 'Operating Expenses'},
    
    '6700': {'name': 'IT & Technology', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6710': {'name': 'Software Subscriptions', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6720': {'name': 'Computer Equipment', 'type': 'Expense', 'category': 'Operating Expenses'},
    
    '6800': {'name': 'Marketing & Advertising', 'type': 'Expense', 'category': 'Operating Expenses'},
    
    '6900': {'name': 'Bank Charges', 'type': 'Expense', 'category': 'Operating Expenses'},
    '6910': {'name': 'Payment Processing Fees', 'type': 'Expense', 'category': 'Operating Expenses'},
    
    # OTHER EXPENSES (7000-7999)
    '7000': {'name': 'Depreciation', 'type': 'Expense', 'category': 'Other Expenses'},
    '7100': {'name': 'Interest Expense', 'type': 'Expense', 'category': 'Other Expenses'},
}


# Category Keywords for Smart Matching
CATEGORY_KEYWORDS = {
    '6100': {  # Office Supplies
        'keywords': [
            'office supplies', 'stationery', 'paper', 'pens', 'pencils',
            'folders', 'binders', 'desk supplies', 'envelopes', 'staplers'
        ],
        'vendors': ['Popular Bookstore', 'Office Depot', 'Staples']
    },
    
    '6120': {  # Printer Supplies
        'keywords': [
            'printer', 'ink', 'toner', 'cartridge', 'printing supplies'
        ],
        'vendors': []
    },
    
    '6200': {  # Professional Services
        'keywords': [
            'professional services', 'consulting', 'advisory', 'consultant',
            'professional fees', 'retainer'
        ],
        'vendors': []
    },
    
    '6210': {  # Accounting Fees
        'keywords': [
            'accounting', 'bookkeeping', 'tax preparation', 'audit',
            'accountant', 'cpa', 'tax filing'
        ],
        'vendors': []
    },
    
    '6220': {  # Legal Fees
        'keywords': [
            'legal', 'lawyer', 'attorney', 'law firm', 'legal services',
            'litigation', 'corporate secretary'
        ],
        'vendors': []
    },
    
    '6300': {  # Utilities
        'keywords': [
            'utilities', 'utility bill', 'power', 'electricity bill',
            'water bill', 'gas bill'
        ],
        'vendors': ['SP Services', 'City Gas', 'Tenaga Nasional']
    },
    
    '6310': {  # Electricity
        'keywords': [
            'electricity', 'power supply', 'electric', 'electrical'
        ],
        'vendors': ['SP Services', 'Tenaga Nasional', 'TNB']
    },
    
    '6330': {  # Internet & Phone
        'keywords': [
            'internet', 'broadband', 'wifi', 'phone', 'telephone',
            'mobile', 'telecommunications', 'telco', 'data plan'
        ],
        'vendors': ['Singtel', 'StarHub', 'M1', 'Maxis', 'Celcom', 'Digi']
    },
    
    '6400': {  # Rent
        'keywords': [
            'rent', 'rental', 'lease', 'office space', 'premises'
        ],
        'vendors': []
    },
    
    '6500': {  # Insurance
        'keywords': [
            'insurance', 'insurance premium', 'coverage', 'policy'
        ],
        'vendors': ['AIA', 'Prudential', 'Great Eastern', 'AXA']
    },
    
    '6610': {  # Travel
        'keywords': [
            'travel', 'flight', 'hotel', 'accommodation', 'airfare',
            'airline', 'taxi', 'grab', 'transport', 'parking'
        ],
        'vendors': ['Singapore Airlines', 'Grab', 'Uber', 'AirAsia']
    },
    
    '6620': {  # Meals & Entertainment
        'keywords': [
            'meal', 'restaurant', 'food', 'catering', 'lunch', 'dinner',
            'entertainment', 'client entertainment'
        ],
        'vendors': []
    },
    
    '6710': {  # Software
        'keywords': [
            'software', 'subscription', 'saas', 'cloud', 'license',
            'microsoft', 'adobe', 'google workspace', 'dropbox'
        ],
        'vendors': ['Microsoft', 'Adobe', 'Google', 'Dropbox', 'Zoom']
    },
    
    '6720': {  # Computer Equipment
        'keywords': [
            'computer', 'laptop', 'monitor', 'keyboard', 'mouse',
            'hardware', 'it equipment', 'electronics'
        ],
        'vendors': ['Dell', 'HP', 'Lenovo', 'Apple', 'Challenger']
    },
    
    '6800': {  # Marketing
        'keywords': [
            'marketing', 'advertising', 'promotion', 'social media',
            'facebook ads', 'google ads', 'branding', 'design'
        ],
        'vendors': ['Facebook', 'Google Ads', 'Meta']
    },
    
    '6900': {  # Bank Charges
        'keywords': [
            'bank charge', 'bank fee', 'service charge', 'transaction fee',
            'account fee', 'wire transfer'
        ],
        'vendors': ['DBS', 'OCBC', 'UOB', 'Maybank', 'CIMB']
    },
    
    '6910': {  # Payment Processing
        'keywords': [
            'payment processing', 'stripe', 'paypal', 'merchant fee',
            'credit card fee', 'payment gateway'
        ],
        'vendors': ['Stripe', 'PayPal', 'Square', 'Shopify']
    },
    
    # Revenue categories
    '4000': {  # Sales Revenue
        'keywords': [
            'sales', 'product sales', 'goods sold', 'merchandise'
        ],
        'vendors': []
    },
    
    '4100': {  # Service Revenue
        'keywords': [
            'service', 'services rendered', 'professional services',
            'consulting', 'maintenance'
        ],
        'vendors': []
    },
}


# Helper function to get account details
def get_account(account_code):
    """Get account details by code"""
    return CHART_OF_ACCOUNTS.get(str(account_code))


def get_accounts_by_type(account_type):
    """Get all accounts of a specific type (Asset, Liability, Revenue, Expense)"""
    return {
        code: details 
        for code, details in CHART_OF_ACCOUNTS.items() 
        if details['type'] == account_type
    }


def get_expense_accounts():
    """Get all expense accounts for AP categorization"""
    return get_accounts_by_type('Expense')


def get_revenue_accounts():
    """Get all revenue accounts for AR categorization"""
    return get_accounts_by_type('Revenue')


# Test the configuration
if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("CHART OF ACCOUNTS TEST")
    print("=" * 70)
    
    print(f"\nTotal Accounts: {len(CHART_OF_ACCOUNTS)}")
    
    print("\n📊 EXPENSE ACCOUNTS (AP Categories):")
    print("-" * 70)
    expense_accounts = get_expense_accounts()
    for code, details in sorted(expense_accounts.items()):
        print(f"  {code}: {details['name']:30s} ({details['category']})")
    
    print("\n💰 REVENUE ACCOUNTS (AR Categories):")
    print("-" * 70)
    revenue_accounts = get_revenue_accounts()
    for code, details in sorted(revenue_accounts.items()):
        print(f"  {code}: {details['name']:30s} ({details['category']})")
    
    print("\n🔍 CATEGORY KEYWORDS:")
    print("-" * 70)
    print(f"Total categories with keywords: {len(CATEGORY_KEYWORDS)}")
    
    # Show a few examples
    for code in ['6100', '6300', '6710']:
        if code in CATEGORY_KEYWORDS:
            keywords = CATEGORY_KEYWORDS[code]['keywords'][:3]
            print(f"  {code} ({get_account(code)['name']}): {', '.join(keywords)}")
    
    print("\n" + "=" * 70)
    print("✅ CHART OF ACCOUNTS READY!")
    print("=" * 70)