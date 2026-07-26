import cv2
import numpy as np

img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
SCALE = 300 / 25.4
START_Y = 1104.0 / SCALE
SPACING = 48.00 / SCALE

COL_GROUPS = [
    (  1,  45, {'A': 1884.0/SCALE, 'B': 1990.0/SCALE, 'C': 2096.0/SCALE, 'D': 2202.0/SCALE}),
    ( 46,  90, {'A': 1304.0/SCALE, 'B': 1410.0/SCALE, 'C': 1518.0/SCALE, 'D': 1624.0/SCALE}),
    ( 91, 135, {'A':  726.0/SCALE, 'B':  832.0/SCALE, 'C':  938.0/SCALE, 'D': 1044.0/SCALE}),
    (136, 180, {'A':  148.0/SCALE, 'B':  254.0/SCALE, 'C':  360.0/SCALE, 'D':  464.0/SCALE}),
]

def bubble_center(q_id, choice):
    for (q_start, q_end, xs) in COL_GROUPS:
        if q_start <= q_id <= q_end:
            row   = q_id - q_start
            y_mm  = START_Y + row * SPACING
            x_mm  = xs[choice]
            cx = int(x_mm * SCALE)
            cy = int(y_mm * SCALE)
            r  = int(1.75 * SCALE)
            return cx, cy, r

ratios = {'A': [], 'B': [], 'C': [], 'D': []}

for q in range(1, 181):
    for ch in ['A', 'B', 'C', 'D']:
        cx, cy, r = bubble_center(q, ch)
        inner_r = max(6, int(r * 0.70))
        mask = np.zeros_like(gray)
        cv2.circle(mask, (cx, cy), inner_r, 255, -1)
        inv = 255 - gray
        inner_dark = cv2.bitwise_and(inv, mask)
        fill_ratio = float(inner_dark.sum()) / float(mask.sum())
        ratios[ch].append(fill_ratio)

for ch in ['A', 'B', 'C', 'D']:
    arr = ratios[ch]
    print(f"Option {ch}: Min={min(arr):.3f}, Max={max(arr):.3f}, Mean={np.mean(arr):.3f}, Std={np.std(arr):.3f}")

