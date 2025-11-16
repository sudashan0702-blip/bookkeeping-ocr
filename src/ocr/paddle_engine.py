"""
PaddleOCR Engine Module
Primary OCR engine using PaddleOCR for text extraction
Compatible with PaddleOCR 3.x
"""
from paddleocr import PaddleOCR
import cv2
import numpy as np
from PIL import Image
import logging
from typing import List, Dict, Tuple, Optional

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PaddleOCREngine:
    """
    PaddleOCR engine for text extraction
    
    Features:
    - High-accuracy text detection
    - Multi-language support
    - Bounding box extraction
    - Confidence scoring
    """
    
    def __init__(self, lang='en'):
        """
        Initialize PaddleOCR engine (compatible with PaddleOCR 3.x)
        
        Args:
            lang: Language code ('en', 'ch', 'japan', etc.)
        """
        try:
            logger.info("Initializing PaddleOCR engine...")
            
            # Minimal initialization - only 'lang' parameter supported in 3.x
            self.ocr = PaddleOCR(lang=lang)
            
            self.lang = lang
            logger.info(f"✅ PaddleOCR initialized (lang={lang})")
            
        except Exception as e:
            logger.error(f"PaddleOCR initialization failed: {e}")
            raise
    
    def extract_text(self, image_path: str) -> List[Dict]:
        """
        Extract text from image
        
        Args:
            image_path: Path to image file
            
        Returns:
            List of dicts containing text, confidence, and bounding boxes
        """
        try:
            logger.info(f"Extracting text from: {image_path}")
            
            # Run OCR - returns list with OCRResult object
            result = self.ocr.ocr(image_path)
            
            if not result or len(result) == 0:
                logger.warning("No text detected in image")
                return []
            
            # PaddleOCR 3.x returns OCRResult object (dict-like)
            ocr_result = result[0]
            
            # Check if we have the required fields (use dict access, not attributes)
            if 'rec_texts' not in ocr_result or not ocr_result['rec_texts']:
                logger.warning("No text detected in OCR result")
                return []
            
            # Extract data from OCRResult object (use dict access)
            texts = ocr_result['rec_texts']
            scores = ocr_result['rec_scores']
            polys = ocr_result['rec_polys']
            
            # Parse results
            extracted_data = []
            for i in range(len(texts)):
                bbox = polys[i].tolist()  # Convert numpy array to list
                
                data = {
                    'text': texts[i],
                    'confidence': float(scores[i]),
                    'bbox': bbox,
                    'bbox_coords': {
                        'top_left': bbox[0],
                        'top_right': bbox[1],
                        'bottom_right': bbox[2],
                        'bottom_left': bbox[3]
                    }
                }
                extracted_data.append(data)
            
            logger.info(f"✅ Extracted {len(extracted_data)} text lines")
            return extracted_data
            
        except Exception as e:
            logger.error(f"Text extraction failed: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def extract_text_from_array(self, image_array: np.ndarray) -> List[Dict]:
        """
        Extract text from numpy array (preprocessed image)
        
        Args:
            image_array: numpy array image
            
        Returns:
            List of dicts containing text, confidence, and bounding boxes
        """
        try:
            logger.info("Extracting text from array")
            
            # PaddleOCR expects image in correct format
            if len(image_array.shape) == 2:
                # Grayscale - convert to BGR
                image_array = cv2.cvtColor(image_array, cv2.COLOR_GRAY2BGR)
            
            # Run OCR on array
            result = self.ocr.ocr(image_array)
            
            if not result or len(result) == 0:
                logger.warning("No text detected in image array")
                return []
            
            # PaddleOCR 3.x returns OCRResult object
            ocr_result = result[0]
            
            # Check if we have the required fields
            if not hasattr(ocr_result, 'rec_texts') or not ocr_result.rec_texts:
                logger.warning("No text detected in OCR result")
                return []
            
            # Extract data from OCRResult object
            texts = ocr_result.rec_texts
            scores = ocr_result.rec_scores
            polys = ocr_result.rec_polys
            
            # Parse results
            extracted_data = []
            for i in range(len(texts)):
                bbox = polys[i].tolist()  # Convert numpy array to list
                
                data = {
                    'text': texts[i],
                    'confidence': float(scores[i]),
                    'bbox': bbox,
                    'bbox_coords': {
                        'top_left': bbox[0],
                        'top_right': bbox[1],
                        'bottom_right': bbox[2],
                        'bottom_left': bbox[3]
                    }
                }
                extracted_data.append(data)
            
            logger.info(f"✅ Extracted {len(extracted_data)} text lines")
            return extracted_data
            
        except Exception as e:
            logger.error(f"Text extraction from array failed: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def get_full_text(self, extracted_data: List[Dict]) -> str:
        """
        Combine all extracted text into single string
        
        Args:
            extracted_data: List of extracted text dicts
            
        Returns:
            str: Combined text
        """
        return '\n'.join([item['text'] for item in extracted_data])
    
    def get_high_confidence_text(self, extracted_data: List[Dict], 
                                  threshold: float = 0.85) -> List[Dict]:
        """
        Filter text by confidence threshold
        
        Args:
            extracted_data: List of extracted text dicts
            threshold: Minimum confidence (0.0 to 1.0)
            
        Returns:
            List of high-confidence text items
        """
        return [
            item for item in extracted_data 
            if item['confidence'] >= threshold
        ]
    
    def get_average_confidence(self, extracted_data: List[Dict]) -> float:
        """
        Calculate average confidence score
        
        Args:
            extracted_data: List of extracted text dicts
            
        Returns:
            float: Average confidence (0.0 to 1.0)
        """
        if not extracted_data:
            return 0.0
        
        total_confidence = sum(item['confidence'] for item in extracted_data)
        return total_confidence / len(extracted_data)
    
    def get_text_by_region(self, extracted_data: List[Dict], 
                           region: Tuple[int, int, int, int]) -> List[Dict]:
        """
        Get text within specific region
        
        Args:
            extracted_data: List of extracted text dicts
            region: (x1, y1, x2, y2) coordinates
            
        Returns:
            List of text items within region
        """
        x1, y1, x2, y2 = region
        region_text = []
        
        for item in extracted_data:
            bbox = item['bbox']
            # Check if bbox center is within region
            center_x = (bbox[0][0] + bbox[2][0]) / 2
            center_y = (bbox[0][1] + bbox[2][1]) / 2
            
            if x1 <= center_x <= x2 and y1 <= center_y <= y2:
                region_text.append(item)
        
        return region_text
    
    def visualize_results(self, image_path: str, extracted_data: List[Dict], 
                         output_path: str = None) -> np.ndarray:
        """
        Draw bounding boxes on image
        
        Args:
            image_path: Path to original image
            extracted_data: List of extracted text dicts
            output_path: Path to save visualization (optional)
            
        Returns:
            numpy array: Image with bounding boxes
        """
        try:
            # Load image
            image = cv2.imread(image_path)
            
            if image is None:
                logger.error(f"Failed to load image: {image_path}")
                return None
            
            # Draw bounding boxes
            for item in extracted_data:
                bbox = item['bbox']
                text = item['text']
                confidence = item['confidence']
                
                # Convert bbox to integer points
                points = np.array(bbox, dtype=np.int32)
                
                # Choose color based on confidence
                if confidence >= 0.9:
                    color = (0, 255, 0)  # Green - high confidence
                elif confidence >= 0.7:
                    color = (0, 255, 255)  # Yellow - medium confidence
                else:
                    color = (0, 0, 255)  # Red - low confidence
                
                # Draw rectangle
                cv2.polylines(image, [points], True, color, 2)
                
                # Add text label (truncate if too long)
                label = f"{text[:20]}{'...' if len(text) > 20 else ''} ({confidence:.2f})"
                cv2.putText(image, label, (int(bbox[0][0]), int(bbox[0][1] - 10)),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
            
            # Save if output path provided
            if output_path:
                cv2.imwrite(output_path, image)
                logger.info(f"Visualization saved to: {output_path}")
            
            return image
            
        except Exception as e:
            logger.error(f"Visualization failed: {e}")
            import traceback
            traceback.print_exc()
            return None


# Test function
def test_paddle_engine():
    """Test PaddleOCR engine"""
    print("\n" + "=" * 60)
    print("PADDLEOCR ENGINE TEST")
    print("=" * 60 + "\n")
    
    try:
        # Initialize engine
        print("Step 1: Initializing PaddleOCR engine...")
        engine = PaddleOCREngine(lang='en')
        print("✅ Engine initialized\n")
        
        # Check for test image
        test_image = 'data/sample_documents/test_invoice.png'
        import os
        
        if os.path.exists(test_image):
            print(f"Step 2: Testing with image: {test_image}")
            
            # Extract text
            results = engine.extract_text(test_image)
            
            print(f"\n✅ Extracted {len(results)} text lines\n")
            
            if results:
                # Display results
                print("Extracted Text:")
                print("-" * 60)
                for i, item in enumerate(results, 1):
                    print(f"{i}. {item['text']} (confidence: {item['confidence']:.2%})")
                print("-" * 60)
                
                # Calculate average confidence
                avg_conf = engine.get_average_confidence(results)
                print(f"\nAverage Confidence: {avg_conf:.2%}")
                
                # Get full text
                full_text = engine.get_full_text(results)
                print(f"\nFull Text:\n{full_text}")
                
                # Create visualization
                viz_path = 'data/sample_documents/test_invoice_ocr_result.png'
                engine.visualize_results(test_image, results, viz_path)
                print(f"\n✅ Visualization saved: {viz_path}")
            else:
                print("⚠️  No text was extracted from the image")
            
        else:
            print(f"⚠️  No test image found at: {test_image}")
            print("   Run: python test_preprocessing.py")
        
        print("\n" + "=" * 60)
        print("✅ TEST COMPLETE!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_paddle_engine()