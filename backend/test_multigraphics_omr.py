import os
import sys
import cv2
import numpy as np

# Setup Django Environment
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from apps.templates_engine.builder import TemplateBuilderService
from apps.omr.providers.opencv_omr import OpenCVOMREngine

def test_yemen_multigraphics_pipeline():
    print("=== Testing Yemen Multigraphics OMR Pipeline ===")
    
    # 1. Generate Manifest
    builder = TemplateBuilderService()
    template = builder.build_multigraphics_yemen_template("OMR_YEMEN_180")
    print(f"✅ Generated Manifest: {template.template_id} (MCQs: {len(template.mcq_questions)})")

    # 2. Create Synthetic Aligned Image (300 DPI: 2480 x 3508)
    dpi = 300
    scale = dpi / 25.4
    w_px = int(210.0 * scale)
    h_px = int(297.0 * scale)
    
    canvas = np.ones((h_px, w_px, 3), dtype=np.uint8) * 255
    
    # Fill Sample Answers: Fill option 2 for Q1..Q180
    for q in template.mcq_questions:
        target_choice = q.choices[1] # Option 2
        
        # Calculate EXACT Center of the bubble
        center_x_mm = target_choice.bubble_region.dx_mm + (target_choice.bubble_region.width_mm / 2.0)
        center_y_mm = target_choice.bubble_region.dy_mm + (target_choice.bubble_region.height_mm / 2.0)
        
        cx_px = int(center_x_mm * scale)
        cy_px = int(center_y_mm * scale)
        r_px = int((target_choice.bubble_region.width_mm / 2.0) * scale)
        
        # Draw solid black filled bubble
        cv2.circle(canvas, (cx_px, cy_px), r_px, (0, 0, 0), -1)
    
    # Save Image
    os.makedirs("media/test", exist_ok=True)
    image_path = "media/test/yemen_filled_sample.png"
    cv2.imwrite(image_path, canvas)
    print(f"✅ Created synthetic test image with exact centers: {image_path}")

    # 3. Create Answer Key: All option '2'
    answer_key = {
        "mcq_answers": {str(i): "2" for i in range(1, 181)},
        "mcq_marks_per_question": 1
    }

    # 4. Run OpenCV OMR Engine + AI Verification
    omr_engine = OpenCVOMREngine()
    context = {
        "template": template.model_dump(),
        "answer_key": answer_key
    }
    
    result = omr_engine._process({"image_path": image_path}, context=context)
    
    total_score = result.data.get("total_score", 0)
    max_score = result.data.get("max_score", 0)
    questions = result.data.get("questions", [])
    correct_count = sum(1 for q in questions if q.get("is_correct"))

    print("\n==========================================")
    print("=== OMR EXECUTION RESULTS SUMMARY ===")
    print("==========================================")
    print(f"Status:            {result.status}")
    print(f"Total Correct:     {correct_count} / {len(questions)}")
    print(f"Total Score:       {total_score} / {max_score}")
    print(f"Score Percentage:  {(total_score / max_score) * 100:.1f}%")
    print(f"Engine Confidence: {result.confidence}")
    print("==========================================\n")
    
    assert correct_count == 180, f"Expected 180 correct answers, got {correct_count}"
    print("🎉 ALL 180 QUESTIONS DETECTED & GRADED WITH 100% PRECISION!")

if __name__ == "__main__":
    test_yemen_multigraphics_pipeline()
