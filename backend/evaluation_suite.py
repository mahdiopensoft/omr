import cv2
import numpy as np
import os
import random
import copy
from tqdm import tqdm
from sklearn.metrics import confusion_matrix, classification_report
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

from apps.omr.providers.ai_verification import AIBubbleVerifier

def add_noise_to_crop(crop, level='medium'):
    noisy = crop.copy()
    h, w = noisy.shape[:2]
    
    if level == 'none':
        return noisy

    # Rotation
    angle = random.uniform(-15.0, 15.0) if level != 'low' else random.uniform(-5.0, 5.0)
    M = cv2.getRotationMatrix2D((w//2, h//2), angle, 1.0)
    noisy = cv2.warpAffine(noisy, M, (w, h), borderValue=(255, 255, 255))

    # Blur
    if level in ['medium', 'high']:
        k = random.choice([3, 5])
        noisy = cv2.GaussianBlur(noisy, (k, k), 0)

    # Brightness / Contrast
    alpha = random.uniform(0.7, 1.3)
    beta = random.randint(-30, 30)
    noisy = cv2.convertScaleAbs(noisy, alpha=alpha, beta=beta)
    
    return noisy

def run_evaluation():
    print("[1/3] Loading AI Model...")
    verifier = AIBubbleVerifier()
    
    print("[2/3] Generating diverse bubble samples...")
    target_distributions = {
        'empty': 1500,
        'filled': 1500,
        'double_fill': 250, # Represented as filled/crossed in crops
        'crossed': 250,
        'erased': 250
    }
    
    y_true_ai = []
    y_pred_ai = []
    
    # Generate synthetic bubble base images
    # 44x44 bubble crop size (similar to 3.3mm radius at 300 DPI)
    sz = 44
    base_bubble = np.full((sz, sz, 3), 255, dtype=np.uint8)
    cv2.circle(base_bubble, (sz//2, sz//2), sz//2 - 4, (230, 0, 126), 2)
    
    def generate_base_crop(state):
        img = base_bubble.copy()
        if state == 'empty':
            pass
        elif state == 'filled':
            cv2.circle(img, (sz//2, sz//2), sz//2 - 6, (0, 0, 0), -1)
        elif state == 'crossed':
            cv2.circle(img, (sz//2, sz//2), sz//2 - 6, (0, 0, 0), -1)
            cv2.line(img, (5, 5), (sz-5, sz-5), (0, 0, 255), 3)
            cv2.line(img, (sz-5, 5), (5, sz-5), (0, 0, 255), 3)
        elif state == 'erased':
            # partial smudges
            cv2.circle(img, (sz//2, sz//2), sz//2 - 6, (200, 200, 200), -1)
            for _ in range(5):
                rx = random.randint(10, sz-10)
                ry = random.randint(10, sz-10)
                cv2.circle(img, (rx, ry), random.randint(2, 6), (150, 150, 150), -1)
        return img
    
    os.makedirs('media/test/eval', exist_ok=True)
    
    sample_counts = {k: 0 for k in target_distributions}
    total_samples = sum(target_distributions.values())
    
    pbar = tqdm(total=total_samples)
    
    for state, target_count in target_distributions.items():
        if state == 'double_fill': continue # Ignore double fill for single bubble classification
        
        for i in range(target_count):
            crop = generate_base_crop(state)
            noise_level = random.choice(['low', 'medium', 'high'])
            noisy_crop = add_noise_to_crop(crop, level=noise_level)
            
            # Predict
            result = verifier.predict(noisy_crop)
            pred_label = result['label']
            
            y_true_ai.append(state)
            y_pred_ai.append(pred_label)
            
            if i < 5:
                cv2.imwrite(f'media/test/eval/{state}_{i}_noise_{noise_level}.png', noisy_crop)
                
            pbar.update(1)
            
    pbar.close()

    print("\n[3/3] Generating Report...")
    labels = ['empty', 'filled', 'erased', 'crossed']
    
    cm = confusion_matrix(y_true_ai, y_pred_ai, labels=labels)
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=labels, yticklabels=labels)
    plt.ylabel('True Status (Ground Truth)')
    plt.xlabel('AI Predicted Status')
    plt.title('AI Bubble Classification (Real-World Noise Simulation)')
    plt.savefig('media/test/eval/confusion_matrix_ai.png')
    
    report = classification_report(y_true_ai, y_pred_ai, labels=labels)
    print("\n=== AI CLASSIFICATION REPORT ===")
    print(report)
    
    with open('media/test/eval/report.txt', 'w') as f:
        f.write("=== AI CLASSIFICATION REPORT ===\n")
        f.write(report)

if __name__ == "__main__":
    run_evaluation()
