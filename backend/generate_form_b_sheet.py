import cv2
import numpy as np
import os
import json
from PIL import Image, ImageDraw, ImageFont

def generate_form_b_exam_sheet(output_path="media/test_form_b_3cols.png"):
    """
    Generates a NEW 3-Column A4 300 DPI Executive Exam Sheet (Form B).
    Completely different layout from Form A:
    - 3 Columns of MCQ Questions (30 Questions total: Q1-Q10, Q11-Q20, Q21-Q30)
    - 1 Wide Arabic Essay Box at the bottom.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    dpi = 300
    scale = dpi / 25.4  # 11.8110236 pixels per mm
    
    w_px = int(210.0 * scale)
    h_px = int(297.0 * scale)
    
    canvas = np.ones((h_px, w_px, 3), dtype=np.uint8) * 255
    pil_img = Image.fromarray(canvas)
    draw = ImageDraw.Draw(pil_img)
    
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
        draw.rectangle([x1, y1, x2, y2], fill="black")

    # 2. EXECUTIVE HEADER (Form B - Emerald Green Banner)
    h_x1 = int(22.0 * scale)
    h_y1 = int(10.0 * scale)
    h_x2 = int(188.0 * scale)
    h_y2 = int(34.0 * scale)
    
    draw_rounded_rectangle([h_x1, h_y1, h_x2, h_y2], radius=12, fill=(12, 45, 30), outline=(0, 200, 120), width=3)
    draw_rounded_rectangle([h_x1 + 4, h_y1 + 4, h_x2 - 4, h_y2 - 4], radius=8, outline=(220, 180, 80), width=1)
    
    draw.text((w_px // 2 - 380, h_y1 + 14), "NATIONAL UNIVERSITY OF ADVANCED TECHNOLOGY", fill=(255, 255, 255), font=font_title)
    draw.text((w_px // 2 - 270, h_y1 + 65), "3-COLUMN EXAM OMR ANSWER SHEET — FORM B", fill=(220, 245, 230), font=font_header)
    draw.text((w_px // 2 - 310, h_y1 + 105), "Department of Artificial Intelligence | Final Examination 2026", fill=(180, 225, 200), font=font_small)

    # 3. STUDENT PROFILE & BARCODE BLOCK
    st_x1 = int(15.0 * scale)
    st_y1 = int(37.0 * scale)
    st_x2 = int(195.0 * scale)
    st_y2 = int(95.0 * scale)
    
    draw_rounded_rectangle([st_x1, st_y1, st_x2, st_y2], radius=10, fill=(250, 254, 252), outline=(30, 80, 50), width=2)
    draw_rounded_rectangle([st_x1, st_y1, st_x2, st_y1 + 32], radius=8, fill=(225, 245, 235), outline=(170, 220, 190), width=1)
    draw.text((st_x1 + 15, st_y1 + 6), "STUDENT IDENTIFICATION & EXAM METADATA (FORM B)", fill=(10, 60, 35), font=font_bold)
    
    draw.text((st_x1 + 20, st_y1 + 45), "Student Name: Sara Khalid Al-Mansoor", fill=(20, 20, 20), font=font_bold)
    draw.text((st_x1 + 20, st_y1 + 72), "Seat / Roll No: 809412 | Course: AI-401 Advanced Machine Learning", fill=(50, 50, 50), font=font_small)

    # Barcode / QR Code in metadata
    try:
        import qrcode
        qr = qrcode.QRCode(version=1, box_size=12, border=4)
        qr.add_data('{"student_id": "809412", "template_id": "FORM_B_2026", "version": "1.0.3"}')
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white").convert('RGB')
        
        qr_x = int(140.0 * scale)
        qr_y = int(40.0 * scale)
        pil_img.paste(qr_img, (qr_x, qr_y))
    except ImportError:
        pass

    # 4. SECTION 1 BANNER (3 Columns)
    sec_y = int(102.0 * scale)
    draw_rounded_rectangle([int(15.0 * scale), sec_y, int(195.0 * scale), sec_y + 35], radius=6, fill=(18, 48, 32))
    draw.text((int(25.0 * scale), sec_y + 6), "SECTION 1: 3-COLUMN MULTIPLE CHOICE QUESTIONS (Q1 - Q30)", fill="white", font=font_bold)

    # 5. MCQ GRID (Drawn from manifest)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    manifest_path = os.path.join(base_dir, "media/templates/FORM_B_2026_manifest.json")
    with open(manifest_path, 'r') as f:
        template = json.load(f)
        
    for q in template["mcq_questions"]:
        q_id = q["question_id"]
        first_choice = q["choices"][0]["bubble_region"]
        # Do NOT add 10.0mm offset because manifest already includes the fiducial margin!
        q_y_px = int((first_choice["dy_mm"]) * scale)
        q_x_px = int((first_choice["dx_mm"] - 8.0) * scale) 
        draw.text((q_x_px, q_y_px), f"{q_id:02d}.", fill=(0, 0, 0), font=font_small)
        
        for c in q["choices"]:
            reg = c["bubble_region"]
            dx_px = int((reg["dx_mm"]) * scale)
            dy_px = int((reg["dy_mm"]) * scale)
            w_px_val = int(reg["width_mm"] * scale)
            h_px_val = int(reg["height_mm"] * scale)
            
            draw.ellipse([dx_px, dy_px, dx_px + w_px_val, dy_px + h_px_val], outline=(50, 50, 50), width=3)
            char = c["choice"]
            draw.text((dx_px + w_px_val/2 - 5, dy_px + h_px_val/2 - 8), char, fill=(100, 100, 100), font=font_small)
            
    # Draw essay box
    essay = template.get("essay_regions", [])[0]["region"]
    ex_px = int(essay["dx_mm"] * scale)
    ey_px = int(essay["dy_mm"] * scale)
    ew_px = int(essay["width_mm"] * scale)
    eh_px = int(essay["height_mm"] * scale)
    
    draw.rectangle([ex_px, ey_px, ex_px + ew_px, ey_px + eh_px], outline=(0, 0, 0), width=2)
    draw.text((ex_px + 10, ey_px + 10), "Write your essay here (do not write outside the box):", fill=(50, 50, 50), font=font_small)
    
    # Guide lines
    ess_x1 = int(15.0 * scale)
    ess_x2 = int(195.0 * scale)
    for line_y_mm in range(216, 270, 9):
        ly = int(line_y_mm * scale)
        draw.line([ess_x1 + 12, ly, ess_x2 - 12, ly], fill=(205, 230, 215), width=1)
        
    try:
        import arabic_reshaper
        ar_text1 = arabic_reshaper.reshape("خوارزمية الشبكات العصبية التلافيفية تحقق أعلى دقة في تصنيف الصور.")
        ar_text2 = arabic_reshaper.reshape("تم دمج محرك المحاذاة مع محرك OMR لضمان التصحيح الآلي 100%.")
        draw.text((ess_x1 + 30, int(218 * scale)), ar_text1, fill=(20, 40, 80), font=font_arabic)
        draw.text((ess_x1 + 30, int(238 * scale)), ar_text2, fill=(20, 40, 80), font=font_arabic)
    except Exception:
        draw.text((ess_x1 + 25, int(220 * scale)), "Deep Learning CNN Classifier achieves 100% precision in OMR.", fill=(20, 20, 70), font=font_small)

    img_np = np.array(pil_img)
    cv2.imwrite(output_path, img_np)
    print(f"✅ Generated Form B 3-Column CAD exam sheet at: {output_path} ({w_px}x{h_px} px)")
    return output_path

if __name__ == "__main__":
    generate_form_b_exam_sheet()
