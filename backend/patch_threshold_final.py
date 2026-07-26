import re

file_path = '/home/mahdi/Desktop/01_Projects/project_compny/system_platform/backend/fill_and_grade_pasted_sheet.py'

with open(file_path, 'r') as f:
    code = f.read()

new_analyze = """def analyze_bubble_traditional(img_gray, cx, cy, r):
    \"\"\"
    تحليل دقيق ومناعي ضد حبر الطباعة الوردي والرمادي.
    نستخدم عتبة السواد الداكن (pencil_mask = gray < 60).
    \"\"\"
    inner_r = max(6, int(r * 0.75))
    mask = np.zeros_like(img_gray)
    cv2.circle(mask, (cx, cy), inner_r, 255, -1)
    mask_pixels = (mask > 0)
    total_px = np.count_nonzero(mask_pixels)
    if total_px == 0:
        return 'empty', 0.0

    bubble_gray = img_gray[mask_pixels]
    dark_px = np.count_nonzero(bubble_gray < 60)
    fill_ratio = float(dark_px) / float(total_px)

    if fill_ratio < 0.38:
        return 'empty', fill_ratio
    elif fill_ratio < 0.65:
        return 'half_filled', fill_ratio
    else:
        y1_ = max(0, cy - r);  y2_ = min(img_gray.shape[0], cy + r)
        x1_ = max(0, cx - r);  x2_ = min(img_gray.shape[1], cx + r)
        roi = img_gray[y1_:y2_, x1_:x2_].copy()
        mask_roi = mask[y1_:y2_, x1_:x2_]
        roi[mask_roi == 0] = 255
        edges = cv2.Canny(roi, 50, 150)
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=15,
                                 minLineLength=int(r * 0.9), maxLineGap=2)
        if lines is not None and len(lines) >= 3 and fill_ratio > 0.60:
            return 'crossed', fill_ratio
        return 'filled', fill_ratio"""

code = re.sub(
    r"def analyze_bubble_traditional\(.*?return 'filled', fill_ratio",
    new_analyze,
    code,
    flags=re.DOTALL
)

with open(file_path, 'w') as f:
    f.write(code)

print("Threshold patch applied.")
