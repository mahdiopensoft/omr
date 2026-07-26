import os
import django
from datetime import date

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
django.setup()

from apps.academics.models import Department, Course, Exam, AnswerKey
from apps.templates_engine.models import ExamTemplate

# Create Department
dept, _ = Department.objects.get_or_create(code="CS", defaults={"name": "قسم علوم الحاسوب"})

# Create Course
course, _ = Course.objects.get_or_create(code="CS101", defaults={"name": "مقدمة في البرمجة", "department": dept})

# Create Template
template, _ = ExamTemplate.objects.get_or_create(name="قالب الاختبار الافتراضي", defaults={
    "version": "1.0",
    "template_data": {
        "fiducial_marks": [],
        "mcq_questions": [],
        "essay_regions": [],
    }
})

# Create Exam
exam, _ = Exam.objects.get_or_create(name="اختبار تجريبي للاستخراج الشامل", defaults={
    "course": course,
    "template": template,
    "exam_date": date.today(),
    "is_published": True
})

# Create Answer Key
AnswerKey.objects.get_or_create(exam=exam)

print(f"SUCCESS: Test Exam '{exam.name}' created successfully! ID: {exam.id}")
