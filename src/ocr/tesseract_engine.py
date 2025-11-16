"""
Tesseract OCR Engine Module
Fallback OCR engine using Tesseract for text extraction
"""
import pytesseract
import cv2
import numpy as np
from PIL import Image
import logging
from typing import List, Dict, Tuple, Optional

# Set up logging
logger = logging.getLogger(__name__)

# Configure Tesseract path (Windows default installation)
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'


class TesseractEngine:
    """Tesseract OCR engine for text extraction"""
    
    def __init__(self, lang: str = 'eng', config: str = ''):
        """
        Initialize Tesseract OCR engine
        
        Args:
            lang: Language code (default: 'eng' for English)
            config: Custom Tesseract configuration string
        """
        self.lang = lang
        self.config = config if config else '--psm 6'  # Assume uniform text block
        logger.info(f"Initializing Tesseract engine (lang={lang})...")
        
        # Verify Tesseract is installed
        try:
            version = pytesseract.get_tesseract_version()
            logger.info(f"Tesseract version: {version}")
        except Exception as e:
            logger.error(f"Tesseract not found: {e}")
            raise RuntimeError("Tesseract OCR not installed or not in PATH")
    
    def extract_text(self, image_path: str) -> List[Dict]:
        """
        Extract text from image file
        
        Args:
            image_path: Path to image file
            
        Returns:
            List of dictionaries with text, bbox, and confidence
        """
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Could not load image: {image_path}")
            
            return self.extract_text_from_array(image)
            
        except Exception as e:
            logger.error(f"Text extraction failed: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def extract_text_from_array(self, image_array: np.ndarray) -> List[Dict]:
        """
        Extract text from numpy array
        
        Args:
            image_array: Image as numpy array (OpenCV format)
            
        Returns:
            List of dictionaries with text, bbox, and confidence
        """
        try:
            # Convert BGR to RGB for Tesseract
            if len(image_array.shape) == 3:
                image_rgb = cv2.cvtColor(image_array, cv2.COLOR_BGR2RGB)
            else:
                image_rgb = image_array
            
            # Get detailed data with bounding boxes and confidence
            data = pytesseract.image_to_data(
                image_rgb,
                lang=self.lang,
                config=self.config,
                output_type=pytesseract.Output.DICT
            )
            
            # Parse results
            results = []
            n_boxes = len(data['text'])
            
            for i in range(n_boxes):
                # Filter out empty text and low confidence
                text = data['text'][i].strip()
                conf = float(data['conf'][i])
                
                if text and conf > 0:  # Tesseract uses -1 for no confidence
                    x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
                    
                    # Create bounding box in PaddleOCR format for consistency
                    bbox = [
                        [x, y],           # top-left
                        [x + w, y],       # top-right
                        [x + w, y + h],   # bottom-right
                        [x, y + h]        # bottom-left
                    ]
                    
                    results.append({
                        'text': text,
                        'bbox': bbox,
                        'confidence': conf / 100.0  # Convert to 0-1 range
                    })
            
            logger.info(f"Extracted {len(results)} text elements")
            return results
            
        except Exception as e:
            logger.error(f"Text extraction from array failed: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def get_full_text(self, image_path: str) -> str:
        """
        Extract full text without bounding boxes (faster)
        
        Args:
            image_path: Path to image file
            
        Returns:
            Extracted text as string
        """
        try:
            image = Image.open(image_path)
            text = pytesseract.image_to_string(image, lang=self.lang, config=self.config)
            return text.strip()
        except Exception as e:
            logger.error(f"Full text extraction failed: {e}")
            return ""
    
    def get_average_confidence(self, results: List[Dict]) -> float:
        """
        Calculate average confidence from results
        
        Args:
            results: List of OCR results
            
        Returns:
            Average confidence (0-1)
        """
        if not results:
            return 0.0
        
        confidences = [r['confidence'] for r in results]
        return sum(confidences) / len(confidences)
    
    def visualize_results(self, image_path: str, results: List[Dict], 
                         output_path: Optional[str] = None) -> np.ndarray:
        """
        Visualize OCR results with bounding boxes
        
        Args:
            image_path: Path to input image
            results: OCR results
            output_path: Optional path to save visualization
            
        Returns:
            Image array with visualizations
        """
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        # Draw results
        for result in results:
            bbox = result['bbox']
            text = result['text']
            conf = result['confidence']
            
            # Choose color based on confidence
            if conf > 0.9:
                color = (0, 255, 0)  # Green for high confidence
            elif conf > 0.7:
                color = (0, 255, 255)  # Yellow for medium
            else:
                color = (0, 0, 255)  # Red for low confidence
            
            # Convert bbox to integer points
            points = np.array(bbox, dtype=np.int32)
            
            # Draw bounding box
            cv2.polylines(image, [points], True, color, 2)
            
            # Draw text label
            label = f"{text[:20]}... ({conf:.2%})" if len(text) > 20 else f"{text} ({conf:.2%})"
            cv2.putText(image, label, tuple(points[0]), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        # Save if output path provided
        if output_path:
            cv2.imwrite(output_path, image)
            logger.info(f"Visualization saved: {output_path}")
        
        return image


# Test the engine
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("TESSERACT ENGINE TEST")
    print("=" * 60)
    
    # Initialize engine
    print("\nStep 1: Initializing Tesseract engine...")
    try:
        engine = TesseractEngine(lang='eng')
        print("✅ Engine initialized")
    except Exception as e:
        print(f"❌ Failed to initialize: {e}")
        exit(1)
    
    # Test with sample image
    test_image = 'data/sample_documents/test_invoice.png'
    print(f"\nStep 2: Testing with image: {test_image}")
    
    import os
    if not os.path.exists(test_image):
        print(f"❌ Test image not found: {test_image}")
        print("   Run: python create_test_invoice.py first")
        exit(1)
    
    # Extract text
    results = engine.extract_text(test_image)
    print(f"✅ Extracted {len(results)} text elements")
    
    # Display results
    print("\nExtracted Text:")
    print("-" * 60)
    for i, result in enumerate(results, 1):
        print(f"{i:3d}. {result['text']:40s} (conf: {result['confidence']:.2%})")
    print("-" * 60)
    
    # Calculate average confidence
    avg_conf = engine.get_average_confidence(results)
    print(f"\nAverage Confidence: {avg_conf:.2%}")
    
    # Get full text
    full_text = '\n'.join([r['text'] for r in results])
    print("\nFull Text:")
    print(full_text)
    
    # Create visualization
    output_path = test_image.replace('.png', '_tesseract_result.png')
    engine.visualize_results(test_image, results, output_path)
    print(f"\n✅ Visualization saved: {output_path}")
    
    print("\n" + "=" * 60)
    print("✅ TEST COMPLETE!")
    print("=" * 60)