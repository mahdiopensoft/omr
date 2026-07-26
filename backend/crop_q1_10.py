import cv2

img = cv2.imread('/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/02_result_traditional.png')

# Q1..Q10 crop region (Right column, top area)
# X range: 1750 to 2400 px, Y range: 900 to 1600 px
crop = img[900:1600, 1750:2400]

cv2.imwrite('/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/q1_q10_cropped.png', crop)
print("Cropped Q1-Q10 saved.")
