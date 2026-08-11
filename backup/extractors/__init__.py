"""
Extractors Module
Field extraction components for invoice data
Location: src/extractors/__init__.py
"""

from .base_extractor import BaseExtractor
from .invoice_number_extractor import InvoiceNumberExtractor
from .date_extractor import DateExtractor
from .amount_extractor import AmountExtractor
from .counterparty_extractor import CounterpartyExtractor
from .master_extractor import MasterExtractor

__all__ = [
    'BaseExtractor',
    'InvoiceNumberExtractor',
    'DateExtractor',
    'AmountExtractor',
    'CounterpartyExtractor',
    'MasterExtractor',
]

__version__ = '1.0.0'