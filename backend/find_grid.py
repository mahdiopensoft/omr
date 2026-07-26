import cv2
import numpy as np

img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
gray = cv2.GaussianBlur(gray, (5, 5), 0)

circles = cv2.HoughCircles(
    gray, cv2.HOUGH_GRADIENT, dp=1, minDist=25,
    param1=50, param2=20, minRadius=17, maxRadius=24
)

if circles is not None:
    circles = np.round(circles[0, :]).astype("int")
    # Sort circles by Y, then by X
    circles = sorted(circles, key=lambda c: (c[1], c[0]))
    
    # Let's write the circles on an image to see them
    out = img.copy()
    for (x, y, r) in circles:
        cv2.circle(out, (x, y), r, (0, 255, 0), 2)
        cv2.putText(out, f"{x},{y}", (x-20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,0,255), 1)
        
    cv2.imwrite('/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/detected_circles.png', out)
    print("Found", len(circles), "circles. Image saved.")
else:
    print("No circles found")
