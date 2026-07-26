"""
Human Review Models — قائمة المراجعة البشرية.

عندما تكون الثقة منخفضة يتم إرسال الورقة/السؤال
إلى مراجع بشري ليقوم بـ:
- تأكيد النتيجة
- تعديل الدرجة
- كتابة ملاحظات
"""

from django.conf import settings
from django.db import models
from core.mixins import BaseModel


class ReviewTask(BaseModel):
    """مهمة مراجعة بشرية لورقة أو سؤال محدد."""

    class Priority(models.TextChoices):
        HIGH = "high", "عالية — ثقة منخفضة جداً"
        MEDIUM = "medium", "متوسطة — مراجعة سريعة"
        LOW = "low", "منخفضة — تأكيد بسيط"

    class Status(models.TextChoices):
        PENDING = "pending", "قيد الانتظار"
        IN_PROGRESS = "in_progress", "جاري المراجعة"
        COMPLETED = "completed", "مكتملة"
        SKIPPED = "skipped", "تم تخطيها"

    class ReviewType(models.TextChoices):
        FULL_PAPER = "full_paper", "مراجعة ورقة كاملة"
        OMR_QUESTION = "omr_question", "مراجعة سؤال اختياري"
        HTR_QUESTION = "htr_question", "مراجعة سؤال مقالي"
        BARCODE = "barcode", "مراجعة باركود غير مقروء"
        ALIGNMENT = "alignment", "مراجعة محاذاة فاشلة"

    submission = models.ForeignKey(
        "submissions.Submission",
        on_delete=models.CASCADE,
        related_name="review_tasks"
    )

    review_type = models.CharField(max_length=30, choices=ReviewType.choices)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    # السؤال المحدد (إن كان المراجعة لسؤال وليس ورقة كاملة)
    question_number = models.PositiveIntegerField(null=True, blank=True)

    # السبب
    reason = models.TextField(blank=True)
    confidence_at_flag = models.FloatField(default=0.0)

    # النتائج التلقائية (قبل المراجعة)
    auto_result = models.JSONField(null=True, blank=True)

    # المراجع
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="assigned_reviews"
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="completed_reviews"
    )

    # نتيجة المراجعة
    human_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    human_notes = models.TextField(blank=True)
    changes_made = models.JSONField(
        null=True, blank=True,
        help_text="التغييرات التي أجراها المراجع"
    )

    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta(BaseModel.Meta):
        db_table = "review_tasks"
        verbose_name = "مهمة مراجعة"
        verbose_name_plural = "مهام المراجعة"
        indexes = [
            models.Index(fields=["status", "priority"]),
            models.Index(fields=["assigned_to", "status"]),
        ]

    def __str__(self):
        return f"Review [{self.review_type}] — {self.status} — {self.submission_id}"
