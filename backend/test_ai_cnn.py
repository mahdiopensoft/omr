import cv2
import numpy as np
import os
import sys

# Setup Django Environment
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from apps.omr.providers.ai_verification import AIBubbleVerifier

def create_bubble(type_name):
    canvas = np.ones((28, 28), dtype=np.uint8) * 255
    center = (14, 14)
    radius = 11
    stroke = 2

    cv2.circle(canvas, center, radius, 0, stroke)

    if type_name == "EMPTY":
        pass 
    elif type_name == "FILLED":
        cv2.circle(canvas, center, radius - 1, 30, -1)
    elif type_name == "ERASED":
        cv2.circle(canvas, center, radius - 1, 150, -1)
        for _ in range(4):
            pt1 = (np.random.randint(4, 24), np.random.randint(4, 24))
            pt2 = (np.random.randint(4, 24), np.random.randint(4, 24))
            cv2.line(canvas, pt1, pt2, 255, 3)
    elif type_name == "CROSSED":
        cv2.line(canvas, (4, 4), (24, 24), 0, 3)
        cv2.line(canvas, (4, 24), (24, 4), 0, 3)
        
    noise = np.random.randint(-15, 15, canvas.shape, dtype=np.int16)
    canvas = np.clip(canvas.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return canvas

def test_ai():
    print("=========================================================")
    print("=== Testing Internal AI Verifier (PyTorch CNN Model) ===")
    print("=========================================================\n")
    
    verifier = AIBubbleVerifier()
    
    os.makedirs("media/test/bubbles", exist_ok=True)
    
    types = ["EMPTY", "FILLED", "ERASED", "CROSSED"]
    
    for t in types:
        img = create_bubble(t)
        cv2.imwrite(f"media/test/bubbles/{t}.png", img)
        
        prediction = verifier.verify_bubble(img)
        print(f"Real State: [{t:^10}]  =>  AI Predicted: [{prediction.upper():^10}]")
        
    print("\n✅ Test complete! Check generated images in media/test/bubbles/")

if __name__ == "__main__":
    test_ai()
