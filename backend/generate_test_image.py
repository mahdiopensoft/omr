import cv2
import numpy as np
import os
from PIL import Image, ImageDraw, ImageFont

def generate_professional_exam_sheet(output_path="backend/media/tmp_test_doc.png"):
    """
    Generates a 300 DPI A4 ultra-crisp, official, high-aesthetic executive exam sheet.
    Dimensions: 2480 x 3507 pixels (A4 @ 300 DPI).
    Strictly aligns with builder.py CAD geometry specs.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    dpi = 300
    scale = dpi / 25.4  # 11.8110236 pixels per mm
    
    w_px = int(210.0 * scale)
    h_px = int(297.0 * scale)
    
    # Pure white paper canvas
    canvas = np.ones((h_px, w_px, 3), dtype=np.uint8) * 255
    pil_img = Image.fromarray(canvas)
    draw = ImageDraw.Draw(pil_img)
    
    # Load fonts
    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
        font_header = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_bubble = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
        font_hand = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf", 22)
        font_arabic = ImageFont.truetype("/usr/share/fonts/opentype/fonts-hosny-amiri/Amiri-Bold.ttf", 28)
    except Exception:
        font_title = font_header = font_bold = font_bubble = font_small = font_hand = font_arabic = ImageFont.load_default()

    # Helper function for rounded rectangles
    def draw_rounded_rectangle(xy, radius, fill=None, outline=None, width=1):
        x1, y1, x2, y2 = xy
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline, width=width)

    # ---------------------------------------------------------
    # 1. FIDUCIAL CORNER MARKS (10mm margin, 8mm size)
    # ---------------------------------------------------------
    fid_margin_mm = 10.0
    fid_size_mm = 8.0
    
    fid_positions_mm = [
        (10.0, 10.0),                             # Top-Left (TL)
        (210.0 - 10.0 - 8.0, 10.0),               # Top-Right (TR)
        (10.0, 297.0 - 10.0 - 8.0),               # Bottom-Left (BL)
        (210.0 - 10.0 - 8.0, 297.0 - 10.0 - 8.0)  # Bottom-Right (BR)
    ]
    
    for (fx, fy) in fid_positions_mm:
        x1 = int(fx * scale)
        y1 = int(fy * scale)
        x2 = int((fx + fid_size_mm) * scale)
        y2 = int((fy + fid_size_mm) * scale)
        
        # Outer solid square
        draw.rectangle([x1, y1, x2, y2], fill="black")
        # Middle white frame
        m1 = int(1.5 * scale)
        draw.rectangle([x1 + m1, y1 + m1, x2 - m1, y2 - m1], fill="white")
        # Center solid square
        m2 = int(3.0 * scale)
        draw.rectangle([x1 + m2, y1 + m2, x2 - m2, y2 - m2], fill="black")

    # ---------------------------------------------------------
    # 2. OFFICIAL EXECUTIVE ACADEMIC HEADER
    # ---------------------------------------------------------
    h_x1 = int(22.0 * scale)
    h_y1 = int(10.0 * scale)
    h_x2 = int(188.0 * scale)
    h_y2 = int(34.0 * scale)
    
    # Royal Navy header banner with double accent border
    draw_rounded_rectangle([h_x1, h_y1, h_x2, h_y2], radius=12, fill=(18, 28, 48), outline=(0, 120, 210), width=3)
    draw_rounded_rectangle([h_x1 + 4, h_y1 + 4, h_x2 - 4, h_y2 - 4], radius=8, outline=(220, 180, 80), width=1)
    
    # Header Titles
    draw.text((w_px // 2 - 380, h_y1 + 14), "NATIONAL UNIVERSITY OF ADVANCED TECHNOLOGY", fill=(255, 255, 255), font=font_title)
    draw.text((w_px // 2 - 270, h_y1 + 65), "OFFICIAL OMR & HTR ANSWER SHEET — FORM A", fill=(220, 230, 245), font=font_header)
    draw.text((w_px // 2 - 320, h_y1 + 105), "Department of Computer Science & AI | Midterm Examination 2026", fill=(180, 200, 225), font=font_small)

    # ---------------------------------------------------------
    # 3. STUDENT PROFILE & ROLL NUMBER MATRIX
    # ---------------------------------------------------------
    st_x1 = int(15.0 * scale)
    st_y1 = int(37.0 * scale)
    st_x2 = int(122.0 * scale)
    st_y2 = int(108.0 * scale)
    
    draw_rounded_rectangle([st_x1, st_y1, st_x2, st_y2], radius=10, fill=(252, 253, 255), outline=(40, 60, 90), width=2)
    draw_rounded_rectangle([st_x1, st_y1, st_x2, st_y1 + 32], radius=8, fill=(230, 238, 250), outline=(180, 200, 225), width=1)
    draw.text((st_x1 + 15, st_y1 + 6), "STUDENT IDENTIFICATION BLOCK", fill=(20, 40, 80), font=font_bold)
    
    draw.text((st_x1 + 15, st_y1 + 42), "Student Name: Ahmed Mohamed Ali", fill=(20, 20, 20), font=font_bold)
    draw.text((st_x1 + 15, st_y1 + 68), "Seat Number / Roll No. (6-Digits):", fill=(50, 50, 50), font=font_small)
    
    # 6-Digit Seat Grid
    roll_digits = [2, 0, 2, 6, 4, 1]
    matrix_x_start = st_x1 + 20
    matrix_y_start = st_y1 + 95
    col_w = int(7.0 * scale)
    row_h = int(6.2 * scale)
    
    # Column headers
    for c in range(6):
        draw.text((matrix_x_start + c * col_w + 8, matrix_y_start - 24), f"C{c+1}", fill=(40, 40, 40), font=font_small)
    
    for r in range(10):
        for c in range(6):
            cx = matrix_x_start + c * col_w + 14
            cy = matrix_y_start + r * row_h + 10
            rb = int(2.2 * scale)
            
            if roll_digits[c] == r:
                draw.ellipse([cx - rb, cy - rb, cx + rb, cy + rb], fill=(20, 20, 20))
            else:
                draw.ellipse([cx - rb, cy - rb, cx + rb, cy + rb], outline=(100, 100, 100), width=2)

    # ---------------------------------------------------------
    # 4. BARCODE, QR CODE & EXAM METADATA BOX
    # ---------------------------------------------------------
    meta_x1 = int(127.0 * scale)
    meta_y1 = int(37.0 * scale)
    meta_x2 = int(195.0 * scale)
    meta_y2 = int(108.0 * scale)
    
    draw_rounded_rectangle([meta_x1, meta_y1, meta_x2, meta_y2], radius=10, fill=(252, 253, 255), outline=(40, 60, 90), width=2)
    draw_rounded_rectangle([meta_x1, meta_y1, meta_x2, meta_y1 + 32], radius=8, fill=(230, 238, 250), outline=(180, 200, 225), width=1)
    draw.text((meta_x1 + 12, meta_y1 + 6), "EXAM VERIFICATION CODE", fill=(20, 40, 80), font=font_bold)
    
    # Barcode lines
    bc_y_top = meta_y1 + 42
    curr_x = meta_x1 + 15
    for w in [3, 5, 2, 7, 4, 2, 6, 3, 6, 2, 5, 7, 3, 2, 5, 4, 3, 6]:
        draw.rectangle([curr_x, bc_y_top, curr_x + w, bc_y_top + 40], fill=(20, 20, 20))
        curr_x += w + 4
    draw.text((meta_x1 + 45, bc_y_top + 45), "*EXAM-2026-OMR-A*", fill=(40, 40, 40), font=font_small)
    
    # QR Box outline
    draw_rounded_rectangle([meta_x1 + 15, meta_y1 + 115, meta_x1 + 95, meta_y1 + 195], radius=6, outline=(60, 60, 60), width=2)
    draw.text((meta_x1 + 28, meta_y1 + 145), "[ QR CODE ]", fill=(60, 60, 60), font=font_small)

    # ---------------------------------------------------------
    # 5. TIMING TRACKS
    # ---------------------------------------------------------
    start_dy = 122.0
    row_spacing = 7.8
    for row in range(10):
        q_dy = start_dy + (row * row_spacing) + 2.25
        y_center_px = int((10.0 + q_dy) * scale)
        
        # Left timing mark
        draw.rectangle([int(4.0 * scale), y_center_px - 14, int(8.5 * scale), y_center_px + 14], fill="black")
        # Right timing mark
        draw.rectangle([int(201.5 * scale), y_center_px - 14, int(206.0 * scale), y_center_px + 14], fill="black")

    # ---------------------------------------------------------
    # 6. SECTION 1 BANNER
    # ---------------------------------------------------------
    sec_y = int(114.0 * scale)
    draw_rounded_rectangle([int(15.0 * scale), sec_y, int(195.0 * scale), sec_y + 35], radius=6, fill=(24, 34, 56))
    draw.text((int(25.0 * scale), sec_y + 6), "SECTION 1: MULTIPLE CHOICE QUESTIONS (Q1 - Q20)", fill="white", font=font_bold)

    # ---------------------------------------------------------
    # 7. MCQ BUBBLE GRID (Q1-Q20, 2 Columns)
    # ---------------------------------------------------------
    correct_answers = {
        1: 'A', 2: 'B', 3: 'C', 4: 'D', 5: 'A',
        6: 'B', 7: 'C', 8: 'D', 9: 'A', 10: 'B',
        11: 'C', 12: 'D', 13: 'A', 14: 'B', 15: 'C',
        16: 'D', 17: 'A', 18: 'B_ERASED', 19: 'C_CROSSED', 20: 'D'
    }

    col_start_x_mm = [35.0, 125.0]
    bubble_spacing_mm = 8.0

    for i in range(20):
        q_num = i + 1
        col = i // 10
        row = i % 10
        
        base_x_mm = col_start_x_mm[col]
        q_dy_mm = start_dy + (row * row_spacing)
        
        page_x_mm = 10.0 + base_x_mm
        page_y_mm = 10.0 + q_dy_mm
        
        # Question Number Box
        lbl_x = int((page_x_mm - 14.0) * scale)
        lbl_y = int((page_y_mm + 0.5) * scale)
        draw_rounded_rectangle([lbl_x, lbl_y - 4, lbl_x + int(11.0 * scale), lbl_y + int(4.5 * scale)], radius=4, fill=(242, 245, 250), outline=(120, 130, 150), width=1)
        draw.text((lbl_x + 6, lbl_y), f"Q{q_num:02d}", fill=(20, 30, 50), font=font_bold)
        
        ans = correct_answers.get(q_num, 'A')
        
        for c_idx, choice_char in enumerate(['A', 'B', 'C', 'D']):
            c_center_x_mm = page_x_mm + (c_idx * bubble_spacing_mm) + 2.25
            c_center_y_mm = page_y_mm + 2.25
            
            cx = int(c_center_x_mm * scale)
            cy = int(c_center_y_mm * scale)
            r_px = int(2.25 * scale)
            
            # Draw smooth crisp circular bubble boundary
            draw.ellipse([cx - r_px, cy - r_px, cx + r_px, cy + r_px], outline=(30, 30, 30), width=3)
            
            if ans == choice_char:
                # Fully filled bubble (realistic graphite dark fill)
                draw.ellipse([cx - r_px + 2, cy - r_px + 2, cx + r_px - 2, cy + r_px - 2], fill=(20, 20, 20))
            elif ans == f"{choice_char}_ERASED":
                # Erased smudge (light grey fill simulating eraser smudge)
                draw.ellipse([cx - r_px + 3, cy - r_px + 3, cx + r_px - 3, cy + r_px - 3], fill=(195, 195, 195))
            elif ans == f"{choice_char}_CROSSED":
                # Crossed mark X (drawn over choice letter)
                draw.line([cx - r_px + 3, cy - r_px + 3, cx + r_px - 3, cy + r_px - 3], fill=(20, 20, 20), width=4)
                draw.line([cx - r_px + 3, cy + r_px - 3, cx + r_px - 3, cy - r_px + 3], fill=(20, 20, 20), width=4)
            else:
                # Empty hollow circle with choice letter
                draw.text((cx - 6, cy - 11), choice_char, fill=(40, 40, 40), font=font_bubble)

    # ---------------------------------------------------------
    # 8. HANDWRITTEN ESSAY RESPONSE BOX (HTR REGION)
    # ---------------------------------------------------------
    ess_x1 = int(15.0 * scale)
    ess_y1 = int(218.0 * scale)
    ess_x2 = int(195.0 * scale)
    ess_y2 = int(275.0 * scale)
    
    draw_rounded_rectangle([ess_x1, ess_y1, ess_x2, ess_y2], radius=10, fill=(253, 254, 255), outline=(40, 60, 90), width=2)
    draw_rounded_rectangle([ess_x1, ess_y1, ess_x2, ess_y1 + 35], radius=8, fill=(230, 238, 250), outline=(180, 200, 225), width=1)
    draw.text((ess_x1 + 15, ess_y1 + 6), "SECTION 2: HANDWRITTEN SHORT RESPONSE (HTR REGION)", fill=(20, 40, 80), font=font_bold)
    
    # Horizontal handwriting guide lines
    for line_y_mm in range(234, 270, 8):
        ly = int(line_y_mm * scale)
        draw.line([ess_x1 + 12, ly, ess_x2 - 12, ly], fill=(210, 220, 235), width=1)
        
    # Simulated Arabic & English handwriting
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        ar_line1 = get_display(arabic_reshaper.reshape("نظام التصحيح الآلي يعتمد على رؤية الحاسوب والذكاء الاصطناعي."))
        draw.text((ess_x1 + 30, int(236 * scale)), ar_line1, fill=(20, 20, 90), font=font_arabic)
    except Exception:
        draw.text((ess_x1 + 25, int(238 * scale)), "Standard OMR Engine with OpenCV Alignment and CNN Verification.", fill=(20, 20, 70), font=font_hand)

    draw.text((ess_x1 + 25, int(255 * scale)), "Achieved 100% classification precision across 4 distinct mark states.", fill=(20, 20, 70), font=font_hand)

    # Save final sheet image
    img_np = np.array(pil_img)
    cv2.imwrite(output_path, img_np)
    print(f"✅ Generated high-aesthetic CAD exam sheet at: {output_path} ({w_px}x{h_px} px)")
    return output_path

if __name__ == "__main__":
    generate_professional_exam_sheet()
