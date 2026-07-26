"""
Grading Engine Models — الدرجة النهائية المجمعة.

يجمع نتائج OMR + LLM Judge ويحسب الدرجة النهائية.
"""

from django.db import models
from core.mixins import BaseModel


class FinalGrade(BaseModel):
    """الدرجة النهائية لطالب في اختبار."""

    submission = models.OneToOneField(
        "submissions.Submission",
        on_delete=models.CASCADE,
        related_name="final_grade"
    )
    student = models.ForeignKey(
        "academics.Student",
        on_delete=models.CASCADE,
        related_name="grades"
    )
    exam = models.ForeignKey(
        "academics.Exam",
        on_delete=models.CASCADE,
        related_name="grades"
    )

    # الدرجات المفصلة
    mcq_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    mcq_max = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    essay_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    essay_max = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    # الدرجة الإجمالية
    total_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    total_max = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # الحالة
    is_passing = models.BooleanField(default=False)
    is_reviewed = models.BooleanField(default=False)
    confidence = models.FloatField(default=0.0)

    # ملاحظات
    notes = models.TextField(blank=True)

    class Meta(BaseModel.Meta):
        db_table = "final_grades"
        verbose_name = "درجة نهائية"
        verbose_name_plural = "الدرجات النهائية"
        unique_together = [("student", "exam")]
        indexes = [
            models.Index(fields=["exam", "is_passing"]),
        ]

    def __str__(self):
        return f"{self.student} — {self.exam}: {self.total_score}/{self.total_max}"
