import cv2
import numpy as np

img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# Crop the Q1 region around X=2202, Y=1000..1300
roi = gray[1000:1300, 2150:2250]

# Find dark circle center in this ROI
# Inverse threshold
_, thresh = cv2.threshold(roi, 100, 255, cv2.THRESH_BINARY_INV)

# Find contours
cnts, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
print(f"Found {len(cnts)} contours in Q1 D column region:")
for c in cnts:
    area = cv2.contourArea(c)
    if area > 100:
        M = cv2.moments(c)
        if M["m00"] != 0:
            cX = int(M["m10"] / M["m00"]) + 2150
            cY = int(M["m01"] / M["m00"]) + 1000
            print(f"  Center: X={cX}, Y={cY}, Area={area}")

