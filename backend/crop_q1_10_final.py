import cv2

img = cv2.imread('/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/02_result_traditional.png')
crop = img[1000:1700, 1750:2400]
cv2.imwrite('/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/q1_q10_perfect_crop.png', crop)
print("Cropped final perfect Q1-Q10.")
