import cv2
import numpy as np
import fill_and_grade_pasted_sheet as fgs

filled_img = fgs.filled_img
gray_filled = cv2.cvtColor(filled_img, cv2.COLOR_BGR2GRAY)

print("Checking filled_img values for first 5 questions:")
for q in range(1, 6):
    print(f"--- Q{q} (Student choice: {fgs.student_answers[q]}) ---")
    for ch in ['A', 'B', 'C', 'D']:
        cx, cy, r = fgs.bubble_center(q, ch)
        inner_r = max(6, int(r * 0.75))
        mask = np.zeros_like(gray_filled)
        cv2.circle(mask, (cx, cy), inner_r, 255, -1)
        pixels = gray_filled[mask > 0]
        dark_25 = np.count_nonzero(pixels < 30)
        print(f"  {ch}: Min={np.min(pixels)}, Mean={np.mean(pixels):.1f}, Count<30={dark_25}, Total={len(pixels)}")

