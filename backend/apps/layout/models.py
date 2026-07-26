"""
Layout Engine Models — تحليل هيكل الورقة واكتشاف المناطق.

بعد المحاذاة يقوم هذا المحرك بـ:
1. قراءة الباركود / QR Code
2. تحديد مناطق الـ MCQ (الدوائر)
3. تحديد مناطق الكتابة (المقالية)
4. تحديد منطقة الترويسة
5. ربط كل ذلك بالقالب (Template Mapping)
"""

from django.db import models
from core.mixins import BaseModel


class LayoutResult(BaseModel):
    """نتيجة تحليل هيكل الورقة."""

    submission = models.OneToOneField(
        "submissions.Submission",
        on_delete=models.CASCADE,
        related_name="layout_detail"
    )

    status = models.CharField(max_length=20, default="success")
    confidence = models.FloatField(default=0.0)

    # الباركود المستخرج
    barcode_value = models.CharField(max_length=255, blank=True)
    barcode_type = models.CharField(max_length=50, blank=True)  # QR, Code128, etc.

    # البيانات المستخرجة من الباركود
    student_id_from_barcode = models.CharField(max_length=50, blank=True)
    template_id_from_barcode = models.CharField(max_length=100, blank=True)
    exam_version = models.CharField(max_length=10, blank=True)  # A, B, C

    # المناطق المكتشفة
    detected_regions = models.JSONField(
        default=list,
        help_text='[{"type": "mcq_area", "region": {...}, "confidence": 0.95}, ...]'
    )

    # القالب المطابق
    matched_template_id = models.UUIDField(null=True, blank=True)

    provider_used = models.CharField(max_length=50, default="opencv")
    processing_time_ms = models.FloatField(default=0.0)

    class Meta(BaseModel.Meta):
        db_table = "layout_results"
        verbose_name = "نتيجة تحليل الهيكل"
        verbose_name_plural = "نتائج تحليل الهيكل"

    def __str__(self):
        return f"Layout [{self.status}] — barcode={self.barcode_value or '—'}"
