import cv2

img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')

col1_xs = {'A': 1884, 'B': 1990, 'C': 2096, 'D': 2202}
col2_xs = {'A': 1304, 'B': 1410, 'C': 1518, 'D': 1624}
col3_xs = {'A':  726, 'B':  832, 'C':  938, 'D': 1044}
col4_xs = {'A':  148, 'B':  254, 'C':  360, 'D':  464}

Y_START = 1104.0
Y_SPACING = 48.00

groups = [
    (1, 45, col1_xs),
    (46, 90, col2_xs),
    (91, 135, col3_xs),
    (136, 180, col4_xs)
]

for (q_start, q_end, xs) in groups:
    for q_id in range(q_start, q_end + 1):
        row = q_id - q_start
        cy = int(Y_START + row * Y_SPACING)
        for ch, cx in xs.items():
            cv2.circle(img, (cx, cy), 18, (0, 255, 0), 2)

cv2.imwrite('/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/test_grid_alignment2.png', img)
print("Grid 2 saved")
