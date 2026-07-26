import cv2
import numpy as np

img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
gray = cv2.GaussianBlur(gray, (5, 5), 0)

# Detect all circles roughly the size of the bubbles
# R_MM = 1.75 => R_PX = 1.75 * 11.811 = 20.6px
circles = cv2.HoughCircles(
    gray, cv2.HOUGH_GRADIENT, dp=1, minDist=25,
    param1=50, param2=20, minRadius=17, maxRadius=24
)

if circles is not None:
    circles = np.round(circles[0, :]).astype("int")
    # find the circle for Q1 (top right)
    # The rightmost column is x > 1800
    # The top rows are y < 1500
    q1_candidates = [c for c in circles if c[0] > 1800 and c[1] < 1200]
    # sort by y, then by x
    q1_candidates.sort(key=lambda c: (c[1]//20, c[0]))
    
    print("Found circles near Q1:")
    for c in q1_candidates[:10]:
        print(f"X: {c[0]} px, Y: {c[1]} px, R: {c[2]}")
        
    SCALE = 300 / 25.4
    print("In mm:")
    for c in q1_candidates[:10]:
        print(f"X: {c[0]/SCALE:.3f} mm, Y: {c[1]/SCALE:.3f} mm")
else:
    print("No circles found")
