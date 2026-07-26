"""
Academics models — Department, Course, Student, Exam, AnswerKey.
"""

from django.conf import settings
from django.db import models

from core.mixins import BaseModel


class Department(BaseModel):
    """Academic department (e.g., Computer Science, Mathematics)."""
    name = models.CharField(max_length=255, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)

    class Meta(BaseModel.Meta):
        db_table = "departments"
        verbose_name = "قسم"
        verbose_name_plural = "الأقسام"

    def __str__(self):
        return f"{self.code} — {self.name}"


class Course(BaseModel):
    """Academic course/subject."""
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=20, unique=True)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="courses")
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="courses"
    )
    description = models.TextField(blank=True)

    class Meta(BaseModel.Meta):
        db_table = "courses"
        verbose_name = "مادة"
        verbose_name_plural = "المواد"

    def __str__(self):
        return f"{self.code} — {self.name}"


class Student(BaseModel):
    """Student enrolled in the academy."""
    student_number = models.CharField(max_length=50, unique=True, db_index=True)
    full_name = models.CharField(max_length=255)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="students")
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    level = models.PositiveSmallIntegerField(default=1)  # Academic year/level
    is_active = models.BooleanField(default=True)

    class Meta(BaseModel.Meta):
        db_table = "students"
        verbose_name = "طالب"
        verbose_name_plural = "الطلاب"

    def __str__(self):
        return f"{self.student_number} — {self.full_name}"


class Exam(BaseModel):
    """
    An examination instance linked to a course and template.
    """

    class ExamType(models.TextChoices):
        MIDTERM = "midterm", "اختبار نصفي"
        FINAL = "final", "اختبار نهائي"
        QUIZ = "quiz", "اختبار قصير"
        PRACTICE = "practice", "تدريبي"

    name = models.CharField(max_length=255)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="exams")
    exam_type = models.CharField(max_length=20, choices=ExamType.choices, default=ExamType.MIDTERM)
    template = models.ForeignKey(
        "templates_engine.ExamTemplate", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="exams"
    )
    exam_date = models.DateField()
    duration_minutes = models.PositiveIntegerField(default=60)
    total_marks = models.DecimalField(max_digits=6, decimal_places=2, default=100)
    passing_marks = models.DecimalField(max_digits=6, decimal_places=2, default=50)
    is_published = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name="created_exams"
    )

    class Meta(BaseModel.Meta):
        db_table = "exams"
        verbose_name = "اختبار"
        verbose_name_plural = "الاختبارات"

    def __str__(self):
        return f"{self.name} — {self.course.code}"


class AnswerKey(BaseModel):
    """
    Answer key for an exam — stores correct answers for MCQ
    and rubrics for essay questions.
    """
    exam = models.OneToOneField(Exam, on_delete=models.CASCADE, related_name="answer_key")
    mcq_answers = models.JSONField(
        default=dict,
        help_text='{"1": "C", "2": "A", "3": "D", ...}'
    )
    mcq_marks_per_question = models.DecimalField(max_digits=4, decimal_places=2, default=1)
    essay_rubrics = models.JSONField(
        default=list,
        help_text='[{"question_id": 10, "max_score": 5, "criteria": [...]}]'
    )

    class Meta(BaseModel.Meta):
        db_table = "answer_keys"
        verbose_name = "نموذج إجابة"
        verbose_name_plural = "نماذج الإجابة"

    def __str__(self):
        return f"Answer Key — {self.exam.name}"
