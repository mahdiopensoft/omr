import cv2
import numpy as np

img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
gray = cv2.GaussianBlur(gray, (5, 5), 0)

circles = cv2.HoughCircles(
    gray, cv2.HOUGH_GRADIENT, dp=1, minDist=15,
    param1=40, param2=15, minRadius=14, maxRadius=24
)

if circles is not None:
    circles = np.round(circles[0, :]).astype("int")
    
    # Filter Row 1 (Q1, Q46, Q91, Q136) -> Y around 1006px
    row1 = [c for c in circles if 980 <= c[1] <= 1030]
    row1.sort(key=lambda c: c[0])
    
    print(f"Row 1 Circles count: {len(row1)}")
    for c in row1:
        print(f"X: {c[0]} px, Y: {c[1]} px")
        
    # Also find Q45 (bottom row around Y=3100-3200)
    row45 = [c for c in circles if 3100 <= c[1] <= 3250]
    row45.sort(key=lambda c: c[0])
    print(f"\nRow 45 Circles count: {len(row45)}")
    for c in row45:
        print(f"X: {c[0]} px, Y: {c[1]} px")

