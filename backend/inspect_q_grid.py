import cv2
import numpy as np

img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
gray = cv2.GaussianBlur(gray, (5, 5), 0)

circles = cv2.HoughCircles(
    gray, cv2.HOUGH_GRADIENT, dp=1, minDist=20,
    param1=50, param2=18, minRadius=14, maxRadius=24
)

if circles is not None:
    circles = np.round(circles[0, :]).astype("int")
    
    # Filter ONLY circles in the Question Grid area (Y >= 1000)
    q_circles = [c for c in circles if c[1] >= 1000 and c[1] <= 3200]
    
    # Sort by Y then X
    q_circles.sort(key=lambda c: (c[1], c[0]))
    
    print(f"Total question circles detected: {len(q_circles)}")
    
    # Find Q1 (Top-Rightmost group of 4 bubbles: A, B, C, D)
    # Rightmost column D is around X=2188, A is around X=1952
    q1_row = [c for c in q_circles if c[1] < 1120 and c[0] > 1900]
    q1_row.sort(key=lambda c: c[0])
    
    print("Q1 Detected Bubbles (A, B, C, D):")
    for c in q1_row:
        print(f"X: {c[0]} px, Y: {c[1]} px, R: {c[2]}")
        
    # Find Q45 (Bottom-Rightmost group)
    q45_row = [c for c in q_circles if c[1] > 2700 and c[0] > 1900]
    q45_row.sort(key=lambda c: c[0])
    print("\nQ45 Detected Bubbles (A, B, C, D):")
    for c in q45_row[:4]:
        print(f"X: {c[0]} px, Y: {c[1]} px, R: {c[2]}")
        
    # Find Q46 (Column 2 top)
    q46_row = [c for c in q_circles if c[1] < 1120 and 1300 < c[0] < 1700]
    q46_row.sort(key=lambda c: c[0])
    print("\nQ46 Detected Bubbles (A, B, C, D):")
    for c in q46_row:
        print(f"X: {c[0]} px, Y: {c[1]} px, R: {c[2]}")
        
    # Find Q91 (Column 3 top)
    q91_row = [c for c in q_circles if c[1] < 1120 and 700 < c[0] < 1100]
    q91_row.sort(key=lambda c: c[0])
    print("\nQ91 Detected Bubbles (A, B, C, D):")
    for c in q91_row:
        print(f"X: {c[0]} px, Y: {c[1]} px, R: {c[2]}")

    # Find Q136 (Column 4 top)
    q136_row = [c for c in q_circles if c[1] < 1120 and c[0] < 500]
    q136_row.sort(key=lambda c: c[0])
    print("\nQ136 Detected Bubbles (A, B, C, D):")
    for c in q136_row:
        print(f"X: {c[0]} px, Y: {c[1]} px, R: {c[2]}")

