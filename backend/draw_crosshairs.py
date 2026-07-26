import cv2
import math

DPI = 300
SCALE = DPI / 25.4

START_Y  = 89.71
SPACING  = 4.201
R_MM     = 1.75

COL_GROUPS = [
    (  1,  45, {'A': 159.427, 'B': 168.402, 'C': 177.461, 'D': 186.393}),
    ( 46,  90, {'A': 110.467, 'B': 119.465, 'C': 128.439, 'D': 137.414}),
    ( 91, 135, {'A':  61.383, 'B':  70.443, 'C':  79.419, 'D':  88.477}),
    (136, 180, {'A':  12.446, 'B':  21.503, 'C':  30.395, 'D':  39.455}),
]

def bubble_center(q_id, choice):
    for (q_start, q_end, xs) in COL_GROUPS:
        if q_start <= q_id <= q_end:
            row   = q_id - q_start
            y_mm  = START_Y + row * SPACING
            x_mm  = xs[choice]
            cx = int(x_mm * SCALE)
            cy = int(y_mm * SCALE)
            return cx, cy
    return 0,0

img = cv2.imread("../Pasted image.png")
for q in range(1, 181):
    for ch in ['A', 'B', 'C', 'D']:
        cx, cy = bubble_center(q, ch)
        cv2.line(img, (cx-10, cy), (cx+10, cy), (0, 0, 255), 2)
        cv2.line(img, (cx, cy-10), (cx, cy+10), (0, 0, 255), 2)

cv2.imwrite("/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/crosshairs.png", img)
print("Saved to crosshairs.png")
