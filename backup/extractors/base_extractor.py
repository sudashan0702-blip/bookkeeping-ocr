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
        """
        Extract specific field from text
        
        Args:
            text: Raw OCR text
            ocr_data: Optional OCR data with bounding boxes
            
        Returns:
            Dict with extracted data and confidence score
        """
        pass
    
    def clean_text(self, text: str) -> str:
        """Remove extra whitespace and normalize text"""
        # Remove multiple spaces
        text = re.sub(r'\s+', ' ', text)
        # Remove leading/trailing whitespace
        text = text.strip()
        return text
    
    def find_pattern(self, text: str, patterns: List[str]) -> Optional[Tuple[str, float]]:
        """
        Search for patterns in text
        
        Args:
            text: Text to search
            patterns: List of regex patterns
            
        Returns:
            Tuple of (matched_value, confidence) or None
        """
        for i, pattern in enumerate(patterns):
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                # Higher confidence for earlier patterns (more specific)
                confidence = 1.0 - (i * 0.1)
                value = match.group(1) if match.groups() else match.group(0)
                return (self.clean_text(value), max(confidence, 0.5))
        return None
    
    def extract_multiple(self, text: str, patterns: List[str]) -> List[Tuple[str, float]]:
        """
        Extract all matches for patterns
        
        Args:
            text: Text to search
            patterns: List of regex patterns
            
        Returns:
            List of tuples (matched_value, confidence)
        """
        results = []
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                value = match.group(1) if match.groups() else match.group(0)
                results.append((self.clean_text(value), 0.8))
        return results
    
    def get_lines_near(self, text: str, keyword: str, context: int = 2) -> str:
        """
        Get lines of text near a keyword
        
        Args:
            keyword: Word to search for
            context: Number of lines before/after to include
            
        Returns:
            Text context around keyword
        """
        lines = text.split('\n')
        for i, line in enumerate(lines):
            if keyword.lower() in line.lower():
                start = max(0, i - context)
                end = min(len(lines), i + context + 1)
                return '\n'.join(lines[start:end])
        return ""
    
    def normalize_amount(self, amount_str: str) -> Optional[float]:
        """
        Convert amount string to float
        
        Args:
            amount_str: String like "$1,234.56" or "1234.56"
            
        Returns:
            Float value or None if invalid
        """
        try:
            # Remove currency symbols and commas
            clean = re.sub(r'[$,€£¥RM]', '', amount_str)
            clean = clean.strip()
            return float(clean)
        except (ValueError, AttributeError):
            return None
    
    def calculate_confidence(self, found_values: int, total_expected: int) -> float:
        """Calculate extraction confidence score"""
        if total_expected == 0:
            return 0.0
        return min(found_values / total_expected, 1.0)