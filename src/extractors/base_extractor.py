"""
Base Extractor Class
Abstract base class for all field extractors
Location: src/extractors/base_extractor.py
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Tuple, Optional
import re


class BaseExtractor(ABC):
    """Abstract base class for field extractors"""
    
    def __init__(self):
        self.confidence_threshold = 0.7
    
    @abstractmethod
    def extract(self, text: str, ocr_data: Dict = None) -> Dict:
        """Extract specific field from text"""
        pass
    
    def clean_text(self, text: str) -> str:
        """Remove extra whitespace and normalize text"""
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        return text
    
    def find_pattern(self, text: str, patterns: List[str]) -> Optional[Tuple[str, float]]:
        """Search for patterns in text"""
        for i, pattern in enumerate(patterns):
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                confidence = 1.0 - (i * 0.1)
                value = match.group(1) if match.groups() else match.group(0)
                return (self.clean_text(value), max(confidence, 0.5))
        return None
    
    def normalize_amount(self, amount_str: str) -> Optional[float]:
        """Convert amount string to float"""
        try:
            clean = re.sub(r'[$,€£¥RM]', '', amount_str)
            clean = clean.strip()
            return float(clean)
        except (ValueError, AttributeError):
            return None