import cv2
import json
import os
import numpy as np

backend_path = os.path.dirname(os.path.abspath(__file__))
manifest_path = os.path.join(backend_path, "media/templates/FORM_B_2026_manifest.json")
image_path = os.path.join(backend_path, "media/test_form_b_3cols.png")

with open(manifest_path, 'r') as f:
    template = json.load(f)

img = cv2.imread(image_path)
dpi = template.get("expected_scan_dpi", 300)

def mm_to_px(mm):
    return int(mm * (dpi / 25.4))

# Let's fill some bubbles in MCQ Q1 to Q5
# Q1: choice A - perfectly filled
q1_a = template["mcq_questions"][0]["choices"][0]["bubble_region"]
cx = mm_to_px(q1_a["dx_mm"] + q1_a["width_mm"]/2.0)
cy = mm_to_px(q1_a["dy_mm"] + q1_a["height_mm"]/2.0)
cv2.circle(img, (cx, cy), mm_to_px(3.0), (40, 40, 40), -1)  # Shaded dark

# Q2: choice B - lightly filled
q2_b = template["mcq_questions"][1]["choices"][1]["bubble_region"]
cx = mm_to_px(q2_b["dx_mm"] + q2_b["width_mm"]/2.0)
cy = mm_to_px(q2_b["dy_mm"] + q2_b["height_mm"]/2.0)
cv2.circle(img, (cx, cy), mm_to_px(2.5), (150, 150, 150), -1)  # Lightly shaded (ambiguous)

# Q3: choice C - Crossed (X mark)
q3_c = template["mcq_questions"][2]["choices"][2]["bubble_region"]
ex = mm_to_px(q3_c["dx_mm"])
ey = mm_to_px(q3_c["dy_mm"])
ew = mm_to_px(q3_c["width_mm"])
eh = mm_to_px(q3_c["height_mm"])
cv2.line(img, (ex, ey), (ex+ew, ey+eh), (20, 20, 20), 4)
cv2.line(img, (ex+ew, ey), (ex, ey+eh), (20, 20, 20), 4)

# Q4: choice D - Smudged (erased)
q4_d = template["mcq_questions"][3]["choices"][3]["bubble_region"]
cx = mm_to_px(q4_d["dx_mm"] + q4_d["width_mm"]/2.0)
cy = mm_to_px(q4_d["dy_mm"] + q4_d["height_mm"]/2.0)
cv2.circle(img, (cx, cy), mm_to_px(3.0), (190, 190, 190), -1) # Smudged/Erased greyish

# Q5: choice A & B - multiple filled
q5_a = template["mcq_questions"][4]["choices"][0]["bubble_region"]
q5_b = template["mcq_questions"][4]["choices"][1]["bubble_region"]
cxa = mm_to_px(q5_a["dx_mm"] + q5_a["width_mm"]/2.0)
cya = mm_to_px(q5_a["dy_mm"] + q5_a["height_mm"]/2.0)
cxb = mm_to_px(q5_b["dx_mm"] + q5_b["width_mm"]/2.0)
cyb = mm_to_px(q5_b["dy_mm"] + q5_b["height_mm"]/2.0)
cv2.circle(img, (cxa, cya), mm_to_px(3.0), (30, 30, 30), -1)
cv2.circle(img, (cxb, cyb), mm_to_px(3.0), (30, 30, 30), -1)

output_path = os.path.join(backend_path, "media/test_form_b_filled.png")
cv2.imwrite(output_path, img)
print("Saved filled form to", output_path)
