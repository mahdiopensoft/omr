import os
import django
from datetime import date
from decimal import Decimal

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
django.setup()

from apps.academics.models import Department, Course, Exam, AnswerKey
from apps.templates_engine.models import ExamTemplate

def create_region(x, y, w, h):
    return {
        "dx_mm": x,
        "dy_mm": y,
        "width_mm": w,
        "height_mm": h
    }

def create_bubble(choice, x, y, size=4.5):
    return {
        "choice": choice,
        "bubble_region": create_region(x, y, size, size),
        "safe_region": create_region(x + 0.6, y + 0.6, size - 1.2, size - 1.2),
        "expanded_region": create_region(x - 0.5, y - 0.5, size + 1.0, size + 1.0)
    }

def generate_arabic_omr_grid(start_q, num_q, start_x, start_y, row_spacing=7.8, bubble_spacing=8.0, size=4.5):
    questions = []
    choices = ['أ', 'ب', 'ج', 'د']
    
    for i in range(num_q):
        y = start_y + (i * row_spacing)
        bubbles = []
        for j, c in enumerate(choices):
            x = start_x - (j * bubble_spacing)
            bubbles.append(create_bubble(c, x, y, size))
            
        questions.append({
            "question_id": start_q + i,
            "choices": bubbles
        })
    return questions

def generate_english_omr_grid(start_q, num_q, start_x, start_y, row_spacing=7.8, bubble_spacing=8.0, size=4.5):
    questions = []
    choices = ['A', 'B', 'C', 'D']
    
    for i in range(num_q):
        y = start_y + (i * row_spacing)
        bubbles = []
        for j, c in enumerate(choices):
            x = start_x + (j * bubble_spacing)
            bubbles.append(create_bubble(c, x, y, size))
            
        questions.append({
            "question_id": start_q + i,
            "choices": bubbles
        })
    return questions

def setup_professional_templates():
    print("Clearing old templates...")
    ExamTemplate.objects.all().delete()
    Exam.objects.all().delete()
    AnswerKey.objects.all().delete()
    
    dept1, _ = Department.objects.get_or_create(code="PHYS", defaults={"name": "قسم الفيزياء"})
    dept2, _ = Department.objects.get_or_create(code="ARAB", defaults={"name": "قسم اللغة العربية"})

    course1, _ = Course.objects.get_or_create(code="PHYS101", defaults={"name": "فيزياء عامة 1", "department": dept1})
    course2, _ = Course.objects.get_or_create(code="ARAB101", defaults={"name": "المهارات اللغوية", "department": dept2})

    # ==========================================
    # 1. ARABIC TEMPLATE (40 Questions, 2 Cols)
    # ==========================================
    arab_mcqs = []
    arab_grid_lines = []
    
    arab_mcqs.extend(generate_arabic_omr_grid(start_q=1, num_q=20, start_x=185, start_y=122))
    arab_mcqs.extend(generate_arabic_omr_grid(start_q=21, num_q=20, start_x=95, start_y=122))

    arab_grid_lines.append({"x1": 15, "y1": 115, "x2": 195, "y2": 115, "thickness": 0.8}) 
    arab_grid_lines.append({"x1": 15, "y1": 280, "x2": 195, "y2": 280, "thickness": 0.8}) 
    arab_grid_lines.append({"x1": 15, "y1": 115, "x2": 15, "y2": 280, "thickness": 0.8})  
    arab_grid_lines.append({"x1": 195, "y1": 115, "x2": 195, "y2": 280, "thickness": 0.8}) 
    arab_grid_lines.append({"x1": 105, "y1": 115, "x2": 105, "y2": 280, "thickness": 0.5})
    arab_grid_lines.append({"x1": 15, "y1": 198, "x2": 195, "y2": 198, "thickness": 0.5})

    arab_template_data = {
        "template_id": "ARAB_101_PRO",
        "description": "قالب الثانوية العامة للغة العربية (40 سؤال)",
        "paper_size": "A4",
        "dpi": 300,
        "fiducials": [
            {"id": "TL", "x_mm": 10, "y_mm": 10, "width_mm": 6, "height_mm": 6, "type": "circle"},
            {"id": "TR", "x_mm": 200, "y_mm": 10, "width_mm": 6, "height_mm": 6, "type": "circle"},
            {"id": "BL", "x_mm": 10, "y_mm": 287, "width_mm": 6, "height_mm": 6, "type": "circle"},
            {"id": "BR", "x_mm": 200, "y_mm": 287, "width_mm": 6, "height_mm": 6, "type": "circle"}
        ],
        "barcode": {
            "dx_mm": 142,
            "dy_mm": 18,
            "width_mm": 48,
            "height_mm": 14,
            "symbology": "CODE128"
        },
        "mcq_questions": arab_mcqs,
        "essay_regions": [],
        "grid_lines": arab_grid_lines
    }

    t_arab = ExamTemplate.objects.create(
        name="قالب العربية الاحترافي",
        version="v1.0",
        template_data=arab_template_data,
        is_active=True
    )
    
    exam_arab = Exam.objects.create(
        course=course2,
        template=t_arab,
        name="الاختبار النهائي - مهارات لغوية 101",
        exam_date=date.today(),
        passing_marks=Decimal('50.00')
    )
    
    mcq_answers_arab = {}
    for i in range(1, 41):
        mcq_answers_arab[str(i)] = "أ"
        
    AnswerKey.objects.create(
        exam=exam_arab,
        mcq_answers=mcq_answers_arab,
        mcq_marks_per_question=Decimal('2.50')
    )


    # ==========================================
    # 2. PHYSICS TEMPLATE (20 Questions + 2 Essays)
    # ==========================================
    phys_mcqs = []
    phys_grid_lines = []
    
    phys_mcqs.extend(generate_english_omr_grid(start_q=1, num_q=10, start_x=35, start_y=122, row_spacing=7.8, bubble_spacing=8.0))
    phys_mcqs.extend(generate_english_omr_grid(start_q=11, num_q=10, start_x=125, start_y=122, row_spacing=7.8, bubble_spacing=8.0))

    phys_grid_lines.append({"x1": 12, "y1": 110, "x2": 198, "y2": 110, "thickness": 0.8}) 
    phys_grid_lines.append({"x1": 12, "y1": 200, "x2": 198, "y2": 200, "thickness": 0.8}) 
    phys_grid_lines.append({"x1": 12, "y1": 110, "x2": 12, "y2": 200, "thickness": 0.8})  
    phys_grid_lines.append({"x1": 198, "y1": 110, "x2": 198, "y2": 200, "thickness": 0.8}) 
    phys_grid_lines.append({"x1": 105, "y1": 110, "x2": 105, "y2": 200, "thickness": 0.5})

    phys_template_data = {
        "template_id": "PHYS_101_PRO",
        "description": "قالب الفيزياء المتقدم (20 سؤال + مقالي)",
        "paper_size": "A4",
        "dpi": 300,
        "fiducials": [
            {"id": "TL", "x_mm": 10, "y_mm": 10, "width_mm": 6, "height_mm": 6, "type": "circle"},
            {"id": "TR", "x_mm": 200, "y_mm": 10, "width_mm": 6, "height_mm": 6, "type": "circle"},
            {"id": "BL", "x_mm": 10, "y_mm": 287, "width_mm": 6, "height_mm": 6, "type": "circle"},
            {"id": "BR", "x_mm": 200, "y_mm": 287, "width_mm": 6, "height_mm": 6, "type": "circle"}
        ],
        "barcode": {
            "dx_mm": 142,
            "dy_mm": 18,
            "width_mm": 48,
            "height_mm": 14,
            "symbology": "CODE128"
        },
        "mcq_questions": phys_mcqs,
        "essay_regions": [
            {
                "question_id": "E1",
                "region": create_region(15, 215, 85, 60),
                "expected_type": "equation",
                "max_score": 10
            },
            {
                "question_id": "E2",
                "region": create_region(110, 215, 85, 60),
                "expected_type": "text",
                "max_score": 10
            }
        ],
        "grid_lines": phys_grid_lines
    }

    t_phys = ExamTemplate.objects.create(
        name="قالب الفيزياء المتقدم",
        version="v1.0",
        template_data=phys_template_data,
        is_active=True
    )

    exam_phys = Exam.objects.create(
        course=course1,
        template=t_phys,
        name="اختبار نصفية - فيزياء 101",
        exam_date=date.today(),
        passing_marks=Decimal('50.00')
    )
    
    mcq_answers_phys = {}
    choices = ['A', 'B', 'C', 'D']
    for i in range(1, 21):
        mcq_answers_phys[str(i)] = choices[i % 4]
        
    AnswerKey.objects.create(
        exam=exam_phys,
        mcq_answers=mcq_answers_phys,
        mcq_marks_per_question=Decimal('4.00')
    )


    print("SUCCESS PRO TEMPLATES v4 CREATED")

if __name__ == "__main__":
    setup_professional_templates()
