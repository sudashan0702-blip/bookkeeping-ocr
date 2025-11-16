"""
OCR Manager Module
Manages multiple OCR engines and selects the best results
"""
import logging
import numpy as np
import sys
import os
from typing import List, Dict, Optional, Tuple

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.ocr.paddle_engine import PaddleOCREngine
from src.ocr.tesseract_engine import TesseractEngine
from src.ocr.preprocessor import ImagePreprocessor

logger = logging.getLogger(__name__)


class OCRManager:
    """
    Manages multiple OCR engines and selects best results
    """
    
    def __init__(self, 
                 lang: str = 'en',
                 confidence_threshold: float = 0.80,
                 use_preprocessing: bool = True):
        """
        Initialize OCR Manager
        
        Args:
            lang: Language code ('en' for English)
            confidence_threshold: Minimum confidence to accept results (default: 0.80)
            use_preprocessing: Whether to try preprocessing (default: True)
        """
        self.lang = lang
        self.confidence_threshold = confidence_threshold
        self.use_preprocessing = use_preprocessing
        
        logger.info("Initializing OCR Manager...")
        
        # Initialize engines
        try:
            self.paddle_engine = PaddleOCREngine(lang=lang)
            logger.info("✅ PaddleOCR engine ready")
        except Exception as e:
            logger.error(f"Failed to initialize PaddleOCR: {e}")
            self.paddle_engine = None
        
        try:
            self.tesseract_engine = TesseractEngine(lang='eng' if lang == 'en' else lang)
            logger.info("✅ Tesseract engine ready")
        except Exception as e:
            logger.error(f"Failed to initialize Tesseract: {e}")
            self.tesseract_engine = None
        
        # Initialize preprocessor if needed
        if self.use_preprocessing:
            self.preprocessor = ImagePreprocessor()
            logger.info("✅ Preprocessor ready")
        else:
            self.preprocessor = None
        
        if not self.paddle_engine and not self.tesseract_engine:
            raise RuntimeError("No OCR engines available!")
        
        logger.info("OCR Manager initialized successfully")
    
    def extract_text(self, 
                     image_path: str,
                     strategy: str = 'best') -> Tuple[List[Dict], Dict]:
        """
        Extract text using optimal strategy
        
        Args:
            image_path: Path to image file
            strategy: OCR strategy
                - 'best': Try both engines, return best results
                - 'paddle': Use only PaddleOCR
                - 'tesseract': Use only Tesseract
                - 'both': Return results from both engines
                
        Returns:
            Tuple of (results, metadata)
            - results: List of OCR results
            - metadata: Dict with engine info, confidence, etc.
        """
        logger.info(f"Extracting text from: {image_path}")
        logger.info(f"Strategy: {strategy}")
        
        results = []
        metadata = {
            'image_path': image_path,
            'strategy': strategy,
            'engines_tried': [],
            'selected_engine': None,
            'confidence': 0.0,
            'preprocessing_applied': False
        }
        
        # Strategy: PaddleOCR only
        if strategy == 'paddle':
            if not self.paddle_engine:
                raise RuntimeError("PaddleOCR engine not available")
            results, meta = self._extract_with_paddle(image_path)
            metadata.update(meta)
            return results, metadata
        
        # Strategy: Tesseract only
        if strategy == 'tesseract':
            if not self.tesseract_engine:
                raise RuntimeError("Tesseract engine not available")
            results, meta = self._extract_with_tesseract(image_path)
            metadata.update(meta)
            return results, metadata
        
        # Strategy: Best (default) or Both
        all_results = []
        
        # Try PaddleOCR first
        if self.paddle_engine:
            paddle_results, paddle_meta = self._extract_with_paddle(image_path)
            all_results.append({
                'engine': 'PaddleOCR',
                'results': paddle_results,
                'metadata': paddle_meta
            })
        
        # Try Tesseract
        if self.tesseract_engine:
            # Only try Tesseract if:
            # 1. Strategy is 'both', OR
            # 2. PaddleOCR confidence is below threshold
            should_try_tesseract = (
                strategy == 'both' or
                not all_results or
                all_results[0]['metadata']['confidence'] < self.confidence_threshold
            )
            
            if should_try_tesseract:
                tesseract_results, tesseract_meta = self._extract_with_tesseract(image_path)
                all_results.append({
                    'engine': 'Tesseract',
                    'results': tesseract_results,
                    'metadata': tesseract_meta
                })
        
        # Return both if requested
        if strategy == 'both':
            return all_results, {'engines': [r['engine'] for r in all_results]}
        
        # Select best results
        if not all_results:
            return [], metadata
        
        best = max(all_results, key=lambda x: x['metadata']['confidence'])
        
        metadata.update(best['metadata'])
        metadata['engines_tried'] = [r['engine'] for r in all_results]
        metadata['all_confidences'] = {r['engine']: r['metadata']['confidence'] 
                                       for r in all_results}
        
        logger.info(f"✅ Selected engine: {best['engine']} "
                   f"(confidence: {best['metadata']['confidence']:.2%})")
        
        return best['results'], metadata
    
    def _extract_with_paddle(self, image_path: str) -> Tuple[List[Dict], Dict]:
        """Extract text using PaddleOCR"""
        logger.info("Trying PaddleOCR...")
        
        try:
            results = self.paddle_engine.extract_text(image_path)
            confidence = self.paddle_engine.get_average_confidence(results)
            
            metadata = {
                'selected_engine': 'PaddleOCR',
                'confidence': confidence,
                'text_count': len(results),
                'preprocessing_applied': False
            }
            
            logger.info(f"PaddleOCR: {len(results)} items, confidence: {confidence:.2%}")
            return results, metadata
            
        except Exception as e:
            logger.error(f"PaddleOCR failed: {e}")
            return [], {'selected_engine': 'PaddleOCR', 'confidence': 0.0, 'error': str(e)}
    
    def _extract_with_tesseract(self, image_path: str) -> Tuple[List[Dict], Dict]:
        """Extract text using Tesseract"""
        logger.info("Trying Tesseract...")
        
        try:
            results = self.tesseract_engine.extract_text(image_path)
            confidence = self.tesseract_engine.get_average_confidence(results)
            
            metadata = {
                'selected_engine': 'Tesseract',
                'confidence': confidence,
                'text_count': len(results),
                'preprocessing_applied': False
            }
            
            logger.info(f"Tesseract: {len(results)} items, confidence: {confidence:.2%}")
            return results, metadata
            
        except Exception as e:
            logger.error(f"Tesseract failed: {e}")
            return [], {'selected_engine': 'Tesseract', 'confidence': 0.0, 'error': str(e)}
    
    def get_combined_text(self, results: List[Dict]) -> str:
        """
        Combine OCR results into full text
        
        Args:
            results: List of OCR results
            
        Returns:
            Combined text string
        """
        return '\n'.join([r['text'] for r in results])
    
    def compare_engines(self, image_path: str) -> Dict:
        """
        Compare results from all available engines
        
        Args:
            image_path: Path to image file
            
        Returns:
            Dictionary with comparison results
        """
        logger.info(f"Comparing engines for: {image_path}")
        
        comparison = {
            'image_path': image_path,
            'engines': []
        }
        
        # Try PaddleOCR
        if self.paddle_engine:
            results, meta = self._extract_with_paddle(image_path)
            comparison['engines'].append({
                'name': 'PaddleOCR',
                'text_count': len(results),
                'confidence': meta['confidence'],
                'results': results
            })
        
        # Try Tesseract
        if self.tesseract_engine:
            results, meta = self._extract_with_tesseract(image_path)
            comparison['engines'].append({
                'name': 'Tesseract',
                'text_count': len(results),
                'confidence': meta['confidence'],
                'results': results
            })
        
        # Determine winner
        if comparison['engines']:
            best = max(comparison['engines'], key=lambda x: x['confidence'])
            comparison['best_engine'] = best['name']
            comparison['best_confidence'] = best['confidence']
        
        return comparison


# Test the manager
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("OCR MANAGER TEST")
    print("=" * 60)
    
    # Initialize manager
    print("\nStep 1: Initializing OCR Manager...")
    manager = OCRManager(lang='en', confidence_threshold=0.80)
    print("✅ Manager initialized")
    
    # Test image
    test_image = 'data/sample_documents/test_invoice.png'
    print(f"\nStep 2: Testing with: {test_image}")
    
    if not os.path.exists(test_image):
        print(f"❌ Test image not found: {test_image}")
        exit(1)
    
    # Test strategy: best
    print("\n" + "-" * 60)
    print("TEST 1: Strategy = 'best' (Auto-select)")
    print("-" * 60)
    results, metadata = manager.extract_text(test_image, strategy='best')
    
    print(f"\n✅ Selected Engine: {metadata['selected_engine']}")
    print(f"   Confidence: {metadata['confidence']:.2%}")
    print(f"   Text elements: {len(results)}")
    print(f"   Engines tried: {metadata.get('engines_tried', [])}")
    
    if 'all_confidences' in metadata:
        print("\n📊 All Engine Confidences:")
        for engine, conf in metadata['all_confidences'].items():
            print(f"   {engine}: {conf:.2%}")
    
    # Test strategy: both
    print("\n" + "-" * 60)
    print("TEST 2: Strategy = 'both' (Compare all)")
    print("-" * 60)
    
    comparison = manager.compare_engines(test_image)
    print("\n📊 Engine Comparison:")
    for engine_data in comparison['engines']:
        print(f"\n{engine_data['name']}:")
        print(f"   Text elements: {engine_data['text_count']}")
        print(f"   Confidence: {engine_data['confidence']:.2%}")
    
    print(f"\n🏆 Winner: {comparison['best_engine']} "
          f"(confidence: {comparison['best_confidence']:.2%})")
    
    # Display sample text
    print("\n" + "-" * 60)
    print("SAMPLE EXTRACTED TEXT (First 10 lines)")
    print("-" * 60)
    for i, item in enumerate(results[:10], 1):
        print(f"{i:2d}. {item['text']:40s} (conf: {item['confidence']:.2%})")
    
    print("\n" + "=" * 60)
    print("✅ OCR MANAGER TEST COMPLETE!")
    print("=" * 60)