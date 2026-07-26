"""
Template Engine models — Exam paper template management.

Templates are the "geometric blueprint" of an exam paper, storing:
- Fiducial mark positions (for alignment)
- MCQ bubble regions (for OMR)
- Essay writing regions (for HTR)
- Barcode region (for identification)

All coordinates are relative to fiducial marks, NOT page edges.
"""

from django.conf import settings
from django.db import models

from core.mixins import BaseModel


class ExamTemplate(BaseModel):
    """
    Exam paper template — the geometric blueprint used for printing
    and for the alignment/OMR/HTR engines to locate regions.
    """
    name = models.CharField(max_length=255)
    version = models.CharField(max_length=20, default="1.0")
    description = models.TextField(blank=True)

    # The complete template definition as JSON
    # Matches TemplateContract from core/contracts.py
    template_data = models.JSONField(
        default=dict,
        help_text="Complete template JSON: fiducials, MCQ regions, essay regions, barcode"
    )

    # Paper specifications
    paper_width_mm = models.FloatField(default=210)  # A4 width
    paper_height_mm = models.FloatField(default=297)  # A4 height
    dpi = models.PositiveIntegerField(default=300)

    # Status
    is_active = models.BooleanField(default=True, db_index=True)
    is_validated = models.BooleanField(default=False)

    # Creator
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="created_templates"
    )

    class Meta(BaseModel.Meta):
        db_table = "exam_templates"
        verbose_name = "قالب اختبار"
        verbose_name_plural = "قوالب الاختبارات"
        unique_together = [("name", "version")]

    def __str__(self):
        return f"{self.name} v{self.version}"

    @property
    def fiducial_marks(self):
        return self.template_data.get("fiducial_marks", [])

    @property
    def mcq_questions(self):
        return self.template_data.get("mcq_questions", [])

    @property
    def essay_regions(self):
        return self.template_data.get("essay_regions", [])

    @property
    def barcode_region(self):
        return self.template_data.get("barcode_region")

    @property
    def total_mcq_count(self):
        return len(self.mcq_questions)

    @property
    def total_essay_count(self):
        return len(self.essay_regions)


class TemplateVersion(BaseModel):
    """
    Version history for templates. Every edit creates a new version
    so we can trace which template version was used for grading.
    """
    template = models.ForeignKey(ExamTemplate, on_delete=models.CASCADE, related_name="versions")
    version = models.CharField(max_length=20)
    template_data_snapshot = models.JSONField(default=dict)
    change_notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True
    )

    class Meta(BaseModel.Meta):
        db_table = "template_versions"
        verbose_name = "نسخة قالب"
        verbose_name_plural = "نسخ القوالب"

    def __str__(self):
        return f"{self.template.name} — v{self.version}"
