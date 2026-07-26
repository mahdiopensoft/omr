import cv2

img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')

SCALE = 300 / 25.4
START_Y_MM = 96.00   # 1133.85 px
SPACING_MM = 4.180   # 49.37 px

col1_xs = {'A': 1884, 'B': 1990, 'C': 2096, 'D': 2202}

for row in range(10):
    cy = int((START_Y_MM + row * SPACING_MM) * SCALE)
    for ch, cx in col1_xs.items():
        cv2.circle(img, (cx, cy), 18, (0, 255, 0), 2)

crop = img[1000:1700, 1750:2400]
cv2.imwrite('/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/test_96mm_q1_10.png', crop)
print("Saved 96mm test crop.")
