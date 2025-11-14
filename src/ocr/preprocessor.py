"""
Image Preprocessing Module for OCR
Cleans and optimizes images for better OCR accuracy
"""
import cv2
import numpy as np
from PIL import Image
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """
    Preprocesses images to improve OCR accuracy
    
    Handles:
    - Grayscale conversion
    - Noise removal
    - Contrast enhancement
    - Rotation correction (deskewing)
    - Border removal
    """
    
    def __init__(self):
        """Initialize the preprocessor"""
        logger.info("ImagePreprocessor initialized")
    
    def convert_to_grayscale(self, image):
        """
        Convert image to grayscale
        
        Args:
            image: numpy array or PIL Image
            
        Returns:
            numpy array: Grayscale image
        """
        try:
            # Convert PIL Image to numpy array if needed
            if isinstance(image, Image.Image):
                image = np.array(image)
            
            # Check if already grayscale
            if len(image.shape) == 2:
                logger.info("Image already grayscale")
                return image
            
            # Convert BGR to grayscale (OpenCV uses BGR)
            if image.shape[2] == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            elif image.shape[2] == 4:  # Handle RGBA
                gray = cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
            else:
                gray = image
            
            logger.info(f"Converted to grayscale: {gray.shape}")
            return gray
            
        except Exception as e:
            logger.error(f"Grayscale conversion error: {e}")
            return image
    
    def remove_noise(self, image, method='bilateral'):
        """
        Remove noise from image using various filters
        
        Args:
            image: numpy array (grayscale)
            method: 'bilateral', 'gaussian', or 'median'
            
        Returns:
            numpy array: Denoised image
        """
        try:
            if method == 'bilateral':
                # Bilateral filter - preserves edges while reducing noise
                denoised = cv2.bilateralFilter(image, 9, 75, 75)
            elif method == 'gaussian':
                # Gaussian blur - general noise reduction
                denoised = cv2.GaussianBlur(image, (5, 5), 0)
            elif method == 'median':
                # Median filter - good for salt-and-pepper noise
                denoised = cv2.medianBlur(image, 5)
            else:
                denoised = image
            
            logger.info(f"Noise removed using {method} filter")
            return denoised
            
        except Exception as e:
            logger.error(f"Noise removal error: {e}")
            return image
    
    def apply_threshold(self, image, method='adaptive'):
        """
        Apply thresholding to enhance contrast
        
        Args:
            image: numpy array (grayscale)
            method: 'adaptive', 'otsu', or 'binary'
            
        Returns:
            numpy array: Thresholded image
        """
        try:
            if method == 'adaptive':
                # Adaptive threshold - handles varying lighting
                thresh = cv2.adaptiveThreshold(
                    image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                    cv2.THRESH_BINARY, 11, 2
                )
            elif method == 'otsu':
                # Otsu's method - automatic threshold calculation
                _, thresh = cv2.threshold(
                    image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
                )
            elif method == 'binary':
                # Simple binary threshold
                _, thresh = cv2.threshold(image, 127, 255, cv2.THRESH_BINARY)
            else:
                thresh = image
            
            logger.info(f"Threshold applied: {method}")
            return thresh
            
        except Exception as e:
            logger.error(f"Thresholding error: {e}")
            return image
    
    def deskew(self, image):
        """
        Correct image rotation/skew
        
        Args:
            image: numpy array (grayscale or binary)
            
        Returns:
            numpy array: Deskewed image
        """
        try:
            # Get image dimensions
            h, w = image.shape[:2]
            
            # Calculate skew angle
            coords = np.column_stack(np.where(image > 0))
            angle = cv2.minAreaRect(coords)[-1]
            
            # Adjust angle
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle
            
            # Only deskew if angle is significant (> 0.5 degrees)
            if abs(angle) < 0.5:
                logger.info("Image already aligned, skipping deskew")
                return image
            
            # Calculate rotation matrix
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            
            # Perform rotation
            rotated = cv2.warpAffine(
                image, M, (w, h),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE
            )
            
            logger.info(f"Image deskewed by {angle:.2f} degrees")
            return rotated
            
        except Exception as e:
            logger.error(f"Deskewing error: {e}")
            return image
    
    def remove_borders(self, image, border_size=10):
        """
        Remove borders from image
        
        Args:
            image: numpy array
            border_size: pixels to remove from each edge
            
        Returns:
            numpy array: Image with borders removed
        """
        try:
            h, w = image.shape[:2]
            
            # Remove borders
            cropped = image[
                border_size:h-border_size,
                border_size:w-border_size
            ]
            
            logger.info(f"Borders removed: {border_size}px")
            return cropped
            
        except Exception as e:
            logger.error(f"Border removal error: {e}")
            return image
    
    def preprocess(self, image_path, denoise_method='bilateral',
                   threshold_method='adaptive', apply_deskew=True):
        """
        Complete preprocessing pipeline
        
        Args:
            image_path: Path to image file
            denoise_method: 'bilateral', 'gaussian', or 'median'
            threshold_method: 'adaptive', 'otsu', or 'binary'
            apply_deskew: Whether to correct rotation
            
        Returns:
            tuple: (original_image, preprocessed_image)
        """
        try:
            logger.info(f"Starting preprocessing: {image_path}")
            
            # Step 1: Load image
            original = cv2.imread(image_path)
            if original is None:
                raise ValueError(f"Could not load image: {image_path}")
            
            logger.info(f"Image loaded: {original.shape}")
            
            # Step 2: Convert to grayscale
            gray = self.convert_to_grayscale(original)
            
            # Step 3: Remove noise
            denoised = self.remove_noise(gray, method=denoise_method)
            
            # Step 4: Apply threshold
            thresh = self.apply_threshold(denoised, method=threshold_method)
            
            # Step 5: Deskew (optional)
            if apply_deskew:
                processed = self.deskew(thresh)
            else:
                processed = thresh
            
            # Step 6: Remove borders
            processed = self.remove_borders(processed, border_size=10)
            
            logger.info("Preprocessing complete!")
            return original, processed
            
        except Exception as e:
            logger.error(f"Preprocessing failed: {e}")
            raise


# Test function
def test_preprocessor():
    """Test the preprocessor with a sample image"""
    print("=" * 60)
    print("IMAGE PREPROCESSOR TEST")
    print("=" * 60)
    
    preprocessor = ImagePreprocessor()
    
    print("\n✅ Preprocessor created successfully!")
    print("\nPreprocessor features:")
    print("  - Grayscale conversion")
    print("  - Noise removal (bilateral/gaussian/median)")
    print("  - Thresholding (adaptive/otsu/binary)")
    print("  - Deskewing (rotation correction)")
    print("  - Border removal")
    print("\n📁 To test with an actual image:")
    print("   1. Place an invoice image in data/sample_documents/")
    print("   2. Run: python src/ocr/preprocessor.py")
    print("\n" + "=" * 60)


if __name__ == "__main__":
    test_preprocessor()