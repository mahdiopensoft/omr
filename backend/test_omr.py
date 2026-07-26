import sys
import os

backend_path = os.path.dirname(os.path.abspath(__file__))
sys.path.append(backend_path)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

import json
from apps.omr.providers.opencv_omr import OpenCVOMREngine

def test_omr():
    manifest_path = os.path.join(backend_path, "media/templates/FORM_B_2026_manifest.json")
    image_path = os.path.join(backend_path, "media/test_form_b_filled.png")
    
    with open(manifest_path, 'r') as f:
        template = json.load(f)
        
    answer_key = {
        "1": "A",
        "2": "B",
        "3": "C",
        "4": "D",
        "5": "A",
        "mcq_marks_per_question": 1
    }
        
    engine = OpenCVOMREngine()
    result = engine._process({"image_path": image_path}, {"template": template, "answer_key": answer_key})
    
    print(f"OMR Status: {result.status}")
    print(f"Overall Confidence: {result.confidence}")
    
    if hasattr(result, "data") and result.data:
        questions = result.data.get("questions", [])
        for i, q in enumerate(questions[:5]): # Print first 5 questions
            print(f"\n--- Q{q['question_id']} ---")
            print(f"Confidences: {q['choice_confidences']}")
            print(f"AI Results: {q.get('ai_results', {})}")
            print(f"Final: State={q['bubble_state']} | Marked={q['marked_choice']} | Confidence={q['final_confidence']}")
    else:
        print(result.errors)

if __name__ == "__main__":
    test_omr()
