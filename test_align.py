import cv2
import numpy as np

# 1. قراءة الصورة
img = cv2.imread('/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png')
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# 2. العثور على الإطار الرئيسي للورقة
# الإطار في الغالب هو أكبر كنتور أسود/داكن
blurred = cv2.GaussianBlur(gray, (5, 5), 0)
_, thresh = cv2.threshold(blurred, 200, 255, cv2.THRESH_BINARY_INV)

contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

# ترتيب الكنتورات حسب المساحة، الإطار الرئيسي سيكون الأكبر
contours = sorted(contours, key=cv2.contourArea, reverse=True)
main_contour = contours[0]

x, y, w, h = cv2.boundingRect(main_contour)
print(f"تم اكتشاف الإطار الرئيسي: x={x}, y={y}, w={w}, h={h}")

# 3. حساب Scale و Offset
# في SVG، الإطار هو: x=5, y=5, width=200, height=287 (بالمليمتر)
SCALE_X = w / 200.0
SCALE_Y = h / 287.0
OFFSET_X = x - (5 * SCALE_X)
OFFSET_Y = y - (5 * SCALE_Y)

print(f"Scale X: {SCALE_X:.2f} px/mm")
print(f"Scale Y: {SCALE_Y:.2f} px/mm")
print(f"Offset X: {OFFSET_X:.2f} px")
print(f"Offset Y: {OFFSET_Y:.2f} px")

# 4. دالة التحويل من mm إلى بكسل
def mm_to_px(x_mm, y_mm):
    px_x = int(OFFSET_X + x_mm * SCALE_X)
    px_y = int(OFFSET_Y + y_mm * SCALE_Y)
    return px_x, px_y

# الإحداثيات الهندسية لبعض الدوائر
START_Y = 96.1
SPACING = 4.2
R_MM = 1.7

# Q1 (العمود الأول الأيمن)
# col=1 -> xs={'A': 159.5, 'B': 168.5, 'C': 177.5, 'D': 186.5}
cx, cy = mm_to_px(159.5, START_Y) 
r = int(R_MM * ((SCALE_X + SCALE_Y)/2))
cv2.circle(img, (cx, cy), r, (0, 0, 255), 3) # أحمر Q1-A

# Q45-D
# row = 44, y = 96.1 + 44*4.2 = 280.9
# col=1 -> D = 186.5
cx, cy = mm_to_px(186.5, START_Y + 44 * SPACING)
cv2.circle(img, (cx, cy), r, (0, 255, 0), 3) # أخضر Q45-D

# Q180-D
# col=4 -> xs={'A': 12.5, ..., 'D': 39.5}
cx, cy = mm_to_px(39.5, START_Y + 44 * SPACING)
cv2.circle(img, (cx, cy), r, (255, 0, 0), 3) # أزرق Q180-D

cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 255), 5) # الإطار

cv2.imwrite('/tmp/align_test.png', img)
print("تم حفظ /tmp/align_test.png")
