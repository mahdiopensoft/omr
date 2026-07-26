import cv2

img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')
SCALE = 300 / 25.4

# Test Q1 A (right column)
cx = int(186.393 * SCALE) # D is 186.393. Wait, A is 159.427
cx_A = int(159.427 * SCALE)
cy = int(89.71 * SCALE)

cv2.circle(img, (cx_A, cy), 50, (0, 0, 255), 5) # Red on A
cv2.circle(img, (int(186.393*SCALE), cy), 50, (255, 0, 0), 5) # Blue on D

# Test Q46 A (second column from right)
cy2 = int(89.71 * SCALE)
cx_A2 = int(110.467 * SCALE)
cv2.circle(img, (cx_A2, cy2), 50, (0, 255, 0), 5) # Green on Q46 A

cv2.imwrite('/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/test_circles.png', img)
