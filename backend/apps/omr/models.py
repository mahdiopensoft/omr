"""
OMR Engine Models — قراءة الدوائر المظللة (Optical Mark Recognition).

يصنف كل دائرة إلى:
- Filled (مظللة بشكل صحيح)
- Empty (فارغة)
- Erased (ممسوحة بالممحاة)
- Crossed (مشطوبة بعلامة X)
- Ambiguous (ملتبسة — تحتاج مراجعة بشرية)

ثم يربط كل دائرة بالسؤال والاختيار المناسب عبر Template Mapping.
"""

from django.db import models
from core.mixins import BaseModel


class OMRSheetResult(BaseModel):
    """نتيجة OMR لورقة كاملة (جميع أسئلة الاختيار من متعدد)."""

    submission = models.OneToOneField(
        "submissions.Submission",
        on_delete=models.CASCADE,
        related_name="omr_detail"
    )

    status = models.CharField(max_length=20, default="success")
    confidence = models.FloatField(default=0.0)

    total_questions = models.PositiveIntegerField(default=0)
    answered_questions = models.PositiveIntegerField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)
    wrong_answers = models.PositiveIntegerField(default=0)
    unanswered = models.PositiveIntegerField(default=0)
    ambiguous_count = models.PositiveIntegerField(default=0)

    # الدرجة المحسوبة
    mcq_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    mcq_max_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    provider_used = models.CharField(max_length=50, default="opencv")
    processing_time_ms = models.FloatField(default=0.0)

    class Meta(BaseModel.Meta):
        db_table = "omr_sheet_results"
        verbose_name = "نتيجة OMR"
        verbose_name_plural = "نتائج OMR"

    def __str__(self):
        return f"OMR [{self.correct_answers}/{self.total_questions}] — {self.submission_id}"


class OMRQuestionResult(BaseModel):
    """نتيجة OMR لسؤال واحد (اختيار من متعدد)."""

    class BubbleState(models.TextChoices):
        EMPTY = "empty", "فارغ"
        FILLED = "filled", "مظلل"
        ERASED = "erased", "ممسوح"
        CROSSED = "crossed", "مشطوب"
        AMBIGUOUS = "ambiguous", "ملتبس"
        MULTIPLE = "multiple", "تظليل متعدد"

    sheet_result = models.ForeignKey(
        OMRSheetResult,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    question_number = models.PositiveIntegerField()
    marked_choice = models.CharField(max_length=5, blank=True, null=True)  # "A", "B", "C", "D"
    correct_choice = models.CharField(max_length=5, blank=True, null=True)
    is_correct = models.BooleanField(null=True)
    bubble_state = models.CharField(
        max_length=20,
        choices=BubbleState.choices,
        default=BubbleState.EMPTY
    )

    # ثقة كل اختيار — أهم شيء للتدقيق
    choice_confidences = models.JSONField(
        default=dict,
        help_text='{"A": 0.05, "B": 0.10, "C": 0.82, "D": 0.03}'
    )
    final_confidence = models.FloatField(default=0.0)

    # إحداثيات المنطقة المقروءة (للتدقيق البصري)
    region_coordinates = models.JSONField(
        null=True, blank=True,
        help_text='{"x": 100, "y": 200, "width": 30, "height": 30}'
    )

    # بيانات البكسل (darkness percentage لكل دائرة)
    darkness_values = models.JSONField(
        null=True, blank=True,
        help_text='{"A": 0.05, "B": 0.08, "C": 0.82, "D": 0.06}'
    )

    marks_awarded = models.DecimalField(max_digits=4, decimal_places=2, default=0)

    class Meta(BaseModel.Meta):
        db_table = "omr_question_results"
        verbose_name = "نتيجة سؤال OMR"
        verbose_name_plural = "نتائج أسئلة OMR"
        ordering = ["question_number"]
        unique_together = [("sheet_result", "question_number")]

    def __str__(self):
        return f"Q{self.question_number}: {self.marked_choice or '—'} (conf={self.final_confidence:.2f})"
