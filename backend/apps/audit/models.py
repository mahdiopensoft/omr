"""
Audit models — Full trace storage for every grading decision.

"Why did the system give this grade?" — This engine answers that question.
"""

from django.conf import settings
from django.db import models

from core.mixins import BaseModel


class AuditLog(BaseModel):
    """
    Complete audit record for a single submission.
    Stores everything needed to explain and defend a grading decision.
    """
    submission = models.ForeignKey(
        "submissions.Submission", on_delete=models.CASCADE,
        related_name="audit_logs"
    )

    # Image references
    raw_image_url = models.TextField(blank=True)
    aligned_image_url = models.TextField(blank=True)

    # Engine payloads (complete JSON snapshots)
    alignment_payload = models.JSONField(null=True, blank=True)
    layout_payload = models.JSONField(null=True, blank=True)
    omr_payload = models.JSONField(null=True, blank=True)
    htr_payload = models.JSONField(null=True, blank=True)
    verification_payload = models.JSONField(null=True, blank=True)
    judge_payload = models.JSONField(null=True, blank=True)
    confidence_payload = models.JSONField(null=True, blank=True)

    # Final results
    final_grade = models.FloatField(null=True, blank=True)
    confidence_score = models.FloatField(null=True, blank=True)
    decision_rule = models.CharField(max_length=30, blank=True)  # auto_accept, quick_review, full_review

    # Human review data
    reviewer = models.ForeignKey(
        getattr(settings, 'AUTH_USER_MODEL', 'auth.User'), on_delete=models.SET_NULL,
        null=True, blank=True, default=None, related_name="reviewed_audits"
    )


    human_changes = models.JSONField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    # Timing
    total_processing_time_ms = models.FloatField(default=0)

    class Meta:
        db_table = "audit_logs"
        ordering = ["-created_at"]
        app_label = 'audit'

    def __str__(self):
        return f"AuditLog({self.submission_id}, score={self.final_grade}/{self.max_grade})"
