"""
Rubric Engine Models — معايير التصحيح التفصيلية.

يفكك الدرجة إلى معايير قابلة للقياس:
  مثال: سؤال عليه 5 درجات
    تعريف المفهوم = 2 درجات
    ذكر السبب = 2 درجات
    إعطاء مثال = 1 درجة
"""

from django.db import models
from core.mixins import BaseModel


class RubricTemplate(BaseModel):
    """قالب روبريك لسؤال مقالي."""

    question_text = models.TextField()
    reference_answer = models.TextField(blank=True)
    max_score = models.DecimalField(max_digits=5, decimal_places=2)

    # المعايير
    criteria = models.JSONField(
        default=list,
        help_text='[{"name": "definition", "description": "...", "points": 2}, ...]'
    )

    # مرتبط بأي اختبار/سؤال
    exam = models.ForeignKey(
        "academics.Exam",
        on_delete=models.CASCADE,
        related_name="rubric_templates",
        null=True, blank=True
    )
    question_number = models.PositiveIntegerField(default=1)

    class Meta(BaseModel.Meta):
        db_table = "rubric_templates"
        verbose_name = "قالب روبريك"
        verbose_name_plural = "قوالب الروبريك"
        app_label = 'rubric'

    def __str__(self):
        return f"Rubric Q{self.question_number}: {self.max_score} marks"
