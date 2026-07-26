import cv2
import numpy as np
import os
import json
from PIL import Image, ImageDraw, ImageFont

def generate_medical_exam_sheet(output_path="media/medical_admission_100_q.png"):
    """
    Generates a 4-Column 100 Question Medical Admission OMR Sheet.
    Includes red theme and specific headers based on user reference.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    dpi = 300
    scale = dpi / 25.4  # 11.8110236 pixels per mm
    
    w_px = int(210.0 * scale)
    h_px = int(297.0 * scale)
    
    canvas = np.ones((h_px, w_px, 3), dtype=np.uint8) * 255
    pil_img = Image.fromarray(canvas)
    draw = ImageDraw.Draw(pil_img)
    
    red_color = (180, 20, 20)
    pink_bg = (255, 220, 220)
    
    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
        font_header = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
        font_bubble = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
        font_arabic = ImageFont.truetype("/usr/share/fonts/opentype/fonts-hosny-amiri/Amiri-Bold.ttf", 26)
    except Exception:
        font_title = font_header = font_bold = font_bubble = font_small = font_arabic = ImageFont.load_default()

    def draw_rounded_rectangle(xy, radius, fill=None, outline=None, width=1):
        x1, y1, x2, y2 = xy
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline, width=width)

    # 1. FIDUCIAL CORNER MARKS (10mm margin, 8mm size)
    fid_margin_mm = 10.0
    fid_size_mm = 8.0
    fid_positions_mm = [
        (10.0, 10.0),
        (210.0 - 10.0 - 8.0, 10.0),
        (10.0, 297.0 - 10.0 - 8.0),
        (210.0 - 10.0 - 8.0, 297.0 - 10.0 - 8.0)
    ]
    
    for (fx, fy) in fid_positions_mm:
        x1 = int(fx * scale)
        y1 = int(fy * scale)
        x2 = int((fx + fid_size_mm) * scale)
        y2 = int((fy + fid_size_mm) * scale)
        
        draw.rectangle([x1, y1, x2, y2], fill="black")
        m1 = int(1.5 * scale)
        draw.rectangle([x1 + m1, y1 + m1, x2 - m1, y2 - m1], fill="white")
        m2 = int(3.0 * scale)
        draw.rectangle([x1 + m2, y1 + m2, x2 - m2, y2 - m2], fill="black")

    # 1.5 TIMING MARKS (Left Edge)
    tm_start_y_mm = 40.0
    tm_spacing_mm = 15.0
    tm_x_mm = 5.0
    tm_w_mm = 4.0
    tm_h_mm = 2.0
    
    for i in range(16):
        ty_mm = tm_start_y_mm + (i * tm_spacing_mm)
        x1 = int(tm_x_mm * scale)
        y1 = int(ty_mm * scale)
        x2 = int((tm_x_mm + tm_w_mm) * scale)
        y2 = int((ty_mm + tm_h_mm) * scale)
        draw.rectangle([x1, y1, x2, y2], fill=red_color)

    # 2. HEADER
    draw.text((w_px // 2 - 400, int(15 * scale)), "Medical Admission Question Paper 2024-25", fill=red_color, font=font_title)
    draw.text((w_px // 2 - 250, int(26 * scale)), "Medical Standard Multipurpose Question", fill=(0,0,0), font=font_header)
    
    # 3. SET CODE BOX
    set_x1 = int((210/2 - 25) * scale)
    set_y1 = int(33 * scale)
    draw_rounded_rectangle([set_x1, set_y1, set_x1 + int(50*scale), set_y1 + int(8*scale)], radius=4, fill=red_color)
    draw.text((set_x1 + 30, set_y1 + 10), "SET CODE", fill="white", font=font_bold)
    
    # Barcode / QR Code
    try:
        import qrcode
        qr = qrcode.QRCode(version=1, box_size=12, border=2)
        qr.add_data('{"template_id": "MEDICAL_100"}')
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white").convert('RGB')
        qr_img = qr_img.resize((150, 150))
        
        qr_x = int(140.0 * scale)
        qr_y = int(45.0 * scale)
        pil_img.paste(qr_img, (qr_x, qr_y))
    except ImportError:
        pass

    # Build manifest
    from apps.templates_engine.builder import TemplateBuilderService
    builder = TemplateBuilderService()
    template_contract = builder.build_medical_template("MEDICAL_100")
    
    template = template_contract.model_dump()
    
    # Draw Columns logic
    for q in template["mcq_questions"]:
        q_id = q["question_id"]
        first_choice = q["choices"][0]["bubble_region"]
        
        q_y_px = int((first_choice["dy_mm"]) * scale)
        q_x_px = int((first_choice["dx_mm"] - 8.0) * scale) 
        
        # Red alternating background logic
        bg_x1 = q_x_px - int(2*scale)
        bg_y1 = q_y_px - int(1*scale)
        bg_x2 = bg_x1 + int(42*scale) # Increased width to cover all options
        bg_y2 = bg_y1 + int(6.5*scale)
        
        if q_id % 2 == 1:
            draw.rectangle([bg_x1, bg_y1, bg_x2, bg_y2], fill=pink_bg)
            
        draw.text((q_x_px, q_y_px), f"{q_id:02d}", fill=red_color, font=font_small)
        
        for c in q["choices"]:
            reg = c["bubble_region"]
            dx_px = int((reg["dx_mm"]) * scale)
            dy_px = int((reg["dy_mm"]) * scale)
            w_px_val = int(reg["width_mm"] * scale)
            h_px_val = int(reg["height_mm"] * scale)
            
            draw.ellipse([dx_px, dy_px, dx_px + w_px_val, dy_px + h_px_val], outline=red_color, width=2)
            char = c["choice"]
            draw.text((dx_px + w_px_val/2 - 5, dy_px + h_px_val/2 - 8), char, fill=red_color, font=font_small)

    img_np = np.array(pil_img)
    cv2.imwrite(output_path, img_np)
    print(f"✅ Generated Medical 100-Q exam sheet at: {output_path} ({w_px}x{h_px} px)")
    return output_path

if __name__ == "__main__":
    import django
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
    generate_medical_exam_sheet()
