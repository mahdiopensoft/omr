"""
Confidence Engine Models — حساب درجة الثقة الإجمالية واتخاذ القرار.

يجمع نتائج الثقة من كل محرك ويحسب الثقة الإجمالية:
  overall = 0.05*alignment + 0.20*omr + 0.40*htr + 0.35*judge

ثم يتخذ القرار:
  ≥ 0.95  → قبول تلقائي (automatic_accept)
  0.80-0.94 → مراجعة سريعة (quick_review)
  0.50-0.79 → مراجعة كاملة (full_review)
  < 0.50  → رفض (reject)
"""

from django.db import models
from core.mixins import BaseModel


class ConfidenceResult(BaseModel):
    """نتيجة حساب الثقة الإجمالية لورقة."""

    class Decision(models.TextChoices):
        AUTO_ACCEPT = "automatic_accept", "قبول تلقائي"
        QUICK_REVIEW = "quick_review", "مراجعة سريعة"
        FULL_REVIEW = "full_review", "مراجعة كاملة"
        REJECT = "reject", "رفض"

    submission = models.OneToOneField(
        "submissions.Submission",
        on_delete=models.CASCADE,
        related_name="confidence_detail"
    )

    # الثقة الإجمالية
    overall_confidence = models.FloatField(default=0.0)
    decision = models.CharField(
        max_length=30,
        choices=Decision.choices,
        default=Decision.FULL_REVIEW
    )

    # تفصيل الثقة لكل محرك
    alignment_confidence = models.FloatField(default=0.0)
    omr_confidence = models.FloatField(default=0.0)
    htr_confidence = models.FloatField(default=0.0)
    judge_confidence = models.FloatField(default=0.0)

    # الأوزان المستخدمة
    weights_used = models.JSONField(
        default=dict,
        help_text='{"alignment": 0.05, "omr": 0.20, "htr": 0.40, "judge": 0.35}'
    )

    # العلامات التحذيرية
    flags = models.JSONField(
        default=list,
        help_text='["low_htr_confidence", "ambiguous_omr_q5", ...]'
    )

    class Meta(BaseModel.Meta):
        db_table = "confidence_results"
        verbose_name = "نتيجة الثقة"
        verbose_name_plural = "نتائج الثقة"

    def __str__(self):
        return f"Confidence: {self.overall_confidence:.2f} → {self.decision}"
