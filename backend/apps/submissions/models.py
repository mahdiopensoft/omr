"""
Submissions models — Paper upload, batch management, and status tracking.
"""

from django.conf import settings
from django.db import models

from core.mixins import BaseModel


class SubmissionBatch(BaseModel):
    """A batch of scanned exam papers uploaded together."""
    name = models.CharField(max_length=255)
    exam = models.ForeignKey("academics.Exam", on_delete=models.CASCADE, related_name="batches")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name="uploaded_batches"
    )
    total_papers = models.PositiveIntegerField(default=0)
    processed_papers = models.PositiveIntegerField(default=0)
    failed_papers = models.PositiveIntegerField(default=0)

    class Status(models.TextChoices):
        PENDING = "pending", "قيد الانتظار"
        PROCESSING = "processing", "جاري المعالجة"
        COMPLETED = "completed", "مكتمل"
        PARTIALLY_COMPLETED = "partially_completed", "مكتمل جزئياً"
        FAILED = "failed", "فشل"

    status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True)

    class Meta(BaseModel.Meta):
        db_table = "submission_batches"
        verbose_name = "دفعة أوراق"
        verbose_name_plural = "دفعات الأوراق"

    def __str__(self):
        return f"Batch: {self.name} ({self.total_papers} papers)"


class Submission(BaseModel):
    """
    A single scanned exam paper moving through the grading pipeline.
    Tracks the status and results at each engine stage.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "قيد الانتظار"
        ALIGNING = "aligning", "جاري المحاذاة"
        OMR_PROCESSING = "omr_processing", "جاري قراءة الدوائر"
        HTR_PROCESSING = "htr_processing", "جاري استخراج النص"
        JUDGING = "judging", "جاري التقييم"
        NEEDS_REVIEW = "needs_review", "يحتاج مراجعة"
        REVIEWED = "reviewed", "تمت المراجعة"
        COMPLETED = "completed", "مكتمل"
        FAILED = "failed", "فشل"

    batch = models.ForeignKey(SubmissionBatch, on_delete=models.CASCADE, related_name="submissions", null=True, blank=True)
    exam = models.ForeignKey("academics.Exam", on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey("academics.Student", on_delete=models.SET_NULL, null=True, blank=True, related_name="submissions")

    # Images
    original_image = models.ImageField(upload_to="uploads/original/%Y/%m/")
    aligned_image = models.ImageField(upload_to="uploads/aligned/%Y/%m/", blank=True)

    # Status tracking
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING, db_index=True)
    current_engine = models.CharField(max_length=50, blank=True)

    # Engine results (stored as JSON for auditability)
    alignment_result = models.JSONField(null=True, blank=True)
    layout_result = models.JSONField(null=True, blank=True)
    omr_result = models.JSONField(null=True, blank=True)
    htr_result = models.JSONField(null=True, blank=True)
    verification_result = models.JSONField(null=True, blank=True)
    judge_result = models.JSONField(null=True, blank=True)
    confidence_result = models.JSONField(null=True, blank=True)

    # Final results
    mcq_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    essay_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    total_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    overall_confidence = models.FloatField(null=True, blank=True)

    # Processing metadata
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_completed_at = models.DateTimeField(null=True, blank=True)
    processing_time_ms = models.FloatField(null=True, blank=True)
    error_message = models.TextField(blank=True)

    class Meta(BaseModel.Meta):
        db_table = "submissions"
        verbose_name = "ورقة اختبار"
        verbose_name_plural = "أوراق الاختبارات"
        indexes = [
            models.Index(fields=["exam", "status"]),
            models.Index(fields=["student", "exam"]),
        ]

    def __str__(self):
        student_name = self.student.full_name if self.student else "Unknown"
        return f"Submission: {student_name} — {self.exam.name} [{self.status}]"
