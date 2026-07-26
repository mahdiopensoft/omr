"""
Verification Engine Models — التحقق من صحة البيانات وتناسقها.

يتحقق من:
1. مطابقة الباركود مع بيانات الطالب
2. تطابق القالب المكتشف مع القالب المسجل
3. عدد الأسئلة المتوقعة vs المكتشفة
4. تناسق البيانات العامة
"""

from django.db import models
from core.mixins import BaseModel


class VerificationResult(BaseModel):
    """نتيجة التحقق من صحة بيانات الورقة."""

    class Status(models.TextChoices):
        PASSED = "passed", "ناجح"
        WARNING = "warning", "تحذير — تناقضات بسيطة"
        FAILED = "failed", "فاشل — مشاكل جوهرية"

    submission = models.OneToOneField(
        "submissions.Submission",
        on_delete=models.CASCADE,
        related_name="verification_detail"
    )

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.FAILED)
    confidence = models.FloatField(default=0.0)

    # فحوصات التحقق
    barcode_verified = models.BooleanField(default=False)
    template_matched = models.BooleanField(default=False)
    student_identified = models.BooleanField(default=False)
    question_count_matched = models.BooleanField(default=False)

    # التفاصيل
    checks_passed = models.PositiveIntegerField(default=0)
    checks_total = models.PositiveIntegerField(default=0)
    issues = models.JSONField(
        default=list,
        help_text='[{"check": "barcode", "status": "failed", "reason": "..."}]'
    )

    processing_time_ms = models.FloatField(default=0.0)

    class Meta(BaseModel.Meta):
        db_table = "verification_results"
        verbose_name = "نتيجة التحقق"
        verbose_name_plural = "نتائج التحقق"

    def __str__(self):
        return f"Verification [{self.status}] — {self.checks_passed}/{self.checks_total}"
