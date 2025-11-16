"""
Create a realistic test invoice image for OCR testing
"""
from PIL import Image, ImageDraw, ImageFont
import os

def create_test_invoice():
    """Create a test invoice image with text"""
    
    print("\n" + "=" * 60)
    print("CREATING TEST INVOICE")
    print("=" * 60 + "\n")
    
    # Create white background
    width, height = 800, 1000
    image = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(image)
    
    # Try to use a nice font, fall back to default if not available
    try:
        title_font = ImageFont.truetype("arial.ttf", 32)
        header_font = ImageFont.truetype("arial.ttf", 20)
        text_font = ImageFont.truetype("arial.ttf", 16)
        print("✅ Using Arial font")
    except:
        # Fallback to default font
        title_font = ImageFont.load_default()
        header_font = ImageFont.load_default()
        text_font = ImageFont.load_default()
        print("⚠️  Using default font (Arial not found)")
    
    # Draw invoice content
    y_position = 30
    
    # Title
    draw.text((50, y_position), "INVOICE", fill='black', font=title_font)
    y_position += 60
    
    # Company info
    company_info = [
        "ABC Company Pte Ltd",
        "123 Business Road",
        "Singapore 123456",
        "Tel: +65 6123 4567"
    ]
    
    for line in company_info:
        draw.text((50, y_position), line, fill='black', font=text_font)
        y_position += 25
    
    y_position += 20
    
    # Invoice details
    invoice_details = [
        ("Invoice No:", "INV-2024-001"),
        ("Date:", "14 Nov 2024"),
        ("Due Date:", "28 Nov 2024"),
        ("Customer ID:", "CUST-001")
    ]
    
    for label, value in invoice_details:
        draw.text((50, y_position), label, fill='black', font=text_font)
        draw.text((250, y_position), value, fill='black', font=text_font)
        y_position += 25
    
    y_position += 30
    
    # Bill to
    draw.text((50, y_position), "BILL TO:", fill='black', font=header_font)
    y_position += 30
    
    bill_to = [
        "XYZ Corporation",
        "456 Client Street",
        "Singapore 654321"
    ]
    
    for line in bill_to:
        draw.text((50, y_position), line, fill='black', font=text_font)
        y_position += 25
    
    y_position += 30
    
    # Items header
    draw.text((50, y_position), "Description", fill='black', font=header_font)
    draw.text((400, y_position), "Qty", fill='black', font=header_font)
    draw.text((500, y_position), "Price", fill='black', font=header_font)
    draw.text((650, y_position), "Amount", fill='black', font=header_font)
    y_position += 30
    
    # Draw line
    draw.line([(50, y_position), (750, y_position)], fill='black', width=2)
    y_position += 20
    
    # Items
    items = [
        ("Office Supplies", "5", "$20.00", "$100.00"),
        ("Printer Cartridges", "2", "$45.00", "$90.00"),
        ("Paper Reams", "10", "$8.50", "$85.00"),
        ("Delivery Charge", "1", "$15.00", "$15.00")
    ]
    
    for desc, qty, price, amount in items:
        draw.text((50, y_position), desc, fill='black', font=text_font)
        draw.text((400, y_position), qty, fill='black', font=text_font)
        draw.text((500, y_position), price, fill='black', font=text_font)
        draw.text((650, y_position), amount, fill='black', font=text_font)
        y_position += 25
    
    y_position += 20
    
    # Draw line
    draw.line([(50, y_position), (750, y_position)], fill='black', width=1)
    y_position += 20
    
    # Totals
    totals = [
        ("Subtotal:", "$290.00"),
        ("GST (9%):", "$26.10"),
        ("TOTAL:", "$316.10")
    ]
    
    for label, value in totals:
        if label == "TOTAL:":
            draw.text((550, y_position), label, fill='black', font=header_font)
            draw.text((650, y_position), value, fill='black', font=header_font)
        else:
            draw.text((550, y_position), label, fill='black', font=text_font)
            draw.text((650, y_position), value, fill='black', font=text_font)
        y_position += 30
    
    y_position += 40
    
    # Payment info
    draw.text((50, y_position), "PAYMENT INFORMATION", fill='black', font=header_font)
    y_position += 30
    
    payment_info = [
        "Bank: ABC Bank",
        "Account Name: ABC Company Pte Ltd",
        "Account No: 123-456-789",
        "Payment Terms: Net 14 days"
    ]
    
    for line in payment_info:
        draw.text((50, y_position), line, fill='black', font=text_font)
        y_position += 25
    
    y_position += 30
    
    # Footer
    draw.text((50, y_position), "Thank you for your business!", fill='gray', font=text_font)
    
    # Save image
    output_path = 'data/sample_documents/test_invoice.png'
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    image.save(output_path)
    
    print(f"✅ Invoice created: {output_path}")
    print(f"   Size: {width}x{height} pixels")
    print(f"   File size: {os.path.getsize(output_path)} bytes")
    
    print("\n" + "=" * 60)
    print("✅ INVOICE CREATION COMPLETE!")
    print("=" * 60)
    print("\nNow run: python src\\ocr\\paddle_engine.py")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    create_test_invoice()