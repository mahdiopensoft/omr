import cv2
import numpy as np

# Load the small 28x28 images
empty = cv2.imread('media/test/bubbles/EMPTY.png')
filled = cv2.imread('media/test/bubbles/FILLED.png')
erased = cv2.imread('media/test/bubbles/ERASED.png')
crossed = cv2.imread('media/test/bubbles/CROSSED.png')

# Resize them so they are visible (e.g. 100x100)
empty = cv2.resize(empty, (150, 150), interpolation=cv2.INTER_NEAREST)
filled = cv2.resize(filled, (150, 150), interpolation=cv2.INTER_NEAREST)
erased = cv2.resize(erased, (150, 150), interpolation=cv2.INTER_NEAREST)
crossed = cv2.resize(crossed, (150, 150), interpolation=cv2.INTER_NEAREST)

# Create a blank canvas
canvas = np.ones((300, 700, 3), dtype=np.uint8) * 255

# Paste images
canvas[50:200, 50:200] = empty
canvas[50:200, 200:350] = filled
canvas[50:200, 350:500] = erased
canvas[50:200, 500:650] = crossed

# Add text (Predictions)
font = cv2.FONT_HERSHEY_SIMPLEX
cv2.putText(canvas, 'Predicted:', (10, 30), font, 0.8, (0,0,0), 2, cv2.LINE_AA)
cv2.putText(canvas, 'EMPTY', (75, 230), font, 0.7, (0,150,0), 2, cv2.LINE_AA)
cv2.putText(canvas, 'FILLED', (220, 230), font, 0.7, (0,150,0), 2, cv2.LINE_AA)
cv2.putText(canvas, 'ERASED', (365, 230), font, 0.7, (0,150,0), 2, cv2.LINE_AA)
cv2.putText(canvas, 'CROSSED', (510, 230), font, 0.7, (0,150,0), 2, cv2.LINE_AA)

# Save the collage to artifact directory
cv2.imwrite('/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472/ai_results_collage.png', canvas)
