"""
Test script for image preprocessing
Creates a sample invoice image and processes it
"""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import cv2
from src.ocr.preprocessor import ImagePreprocessor
import os


def create_sample_invoice():
    """Create a simple test invoice image"""
    # Create blank white image
    width, height = 800, 600
    img = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(img)
    
    # Draw invoice content (simple text)
    text_lines = [
        "INVOICE",
        "",
        "ABC Company Pte Ltd",
        "123 Business Road",
        "Singapore 123456",
        "",
        "Invoice No: INV-2024-001",
        "Date: 14 Nov 2024",
        "",
        "ITEMS:",
        "Office Supplies      $150.00",
        "Delivery Charge      $ 10.00",
        "-----------------------------",
        "Subtotal:            $160.00",
        "GST (9%):            $ 14.40",
        "-----------------------------",
        "TOTAL:               $174.40"
    ]
    
    y = 50
    for line in text_lines:
        draw.text((50, y), line, fill='black')
        y += 30
    
    # Save image
    os.makedirs('data/sample_documents', exist_ok=True)
    img_path = 'data/sample_documents/test_invoice.png'
    img.save(img_path)
    
    print(f"✅ Sample invoice created: {img_path}")
    return img_path


def test_preprocessing():
    """Test the preprocessing pipeline"""
    print("\n" + "=" * 60)
    print("PREPROCESSING PIPELINE TEST")
    print("=" * 60 + "\n")
    
    # Create sample invoice
    print("Step 1: Creating sample invoice...")
    img_path = create_sample_invoice()
    
    # Initialize preprocessor
    print("\nStep 2: Initializing preprocessor...")
    preprocessor = ImagePreprocessor()
    
    # Process image
    print("\nStep 3: Processing image...")
    original, processed = preprocessor.preprocess(img_path)
    
    # Save processed image
    output_path = 'data/sample_documents/test_invoice_processed.png'
    cv2.imwrite(output_path, processed)
    
    print(f"\n✅ Processing complete!")
    print(f"   Original: {img_path}")
    print(f"   Processed: {output_path}")
    print(f"   Original size: {original.shape}")
    print(f"   Processed size: {processed.shape}")
    
    print("\n" + "=" * 60)
    print("TEST PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    test_preprocessing()