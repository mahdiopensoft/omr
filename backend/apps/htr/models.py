"""
HTR Engine Models — استخراج النص اليدوي (Handwritten Text Recognition).

هذا أهم وأعمق محرك في النظام. يأخذ مناطق الكتابة اليدوية
من الورقة ويستخرج النص منها بدقة عالية.

Provider Pattern:
  HTREngine
  ├── TrOCR (Microsoft - Transformer OCR)
  ├── HATFormer (Historic Arabic Text Recognition)
  ├── QwenVL (Vision-Language Model)
  └── FutureHTR

يدعم العربية والإنجليزية والرياضيات والفيزياء.
"""

from django.db import models
from core.mixins import BaseModel


class HTRSheetResult(BaseModel):
    """نتيجة HTR لورقة كاملة (جميع الأسئلة المقالية)."""

    submission = models.OneToOneField(
        "submissions.Submission",
        on_delete=models.CASCADE,
        related_name="htr_detail"
    )

    status = models.CharField(max_length=20, default="success")
    confidence = models.FloatField(default=0.0)

    total_questions = models.PositiveIntegerField(default=0)
    questions_with_text = models.PositiveIntegerField(default=0)
    questions_empty = models.PositiveIntegerField(default=0)

    provider_used = models.CharField(max_length=50, default="trocr")
    processing_time_ms = models.FloatField(default=0.0)

    class Meta(BaseModel.Meta):
        db_table = "htr_sheet_results"
        verbose_name = "نتيجة HTR"
        verbose_name_plural = "نتائج HTR"

    def __str__(self):
        return f"HTR [{self.questions_with_text}/{self.total_questions}] — {self.submission_id}"


class HTRQuestionResult(BaseModel):
    """
    نتيجة HTR لسؤال مقالي واحد.

    يحتفظ بـ:
    - النص المستخرج
    - ثقة كل كلمة (للتدقيق)
    - اللغة المكتشفة
    - صورة المنطقة المقروءة
    """

    sheet_result = models.ForeignKey(
        HTRSheetResult,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    question_number = models.PositiveIntegerField()

    # النص المستخرج
    extracted_text = models.TextField(blank=True)
    extracted_text_corrected = models.TextField(
        blank=True,
        help_text="النص بعد التصحيح اللغوي (Arabic LLM Correction)"
    )

    # ثقة كل كلمة — حاسم للتدقيق
    word_confidences = models.JSONField(
        default=list,
        help_text='[{"word": "الجاذبية", "confidence": 0.95}, ...]'
    )
    overall_confidence = models.FloatField(default=0.0)

    # اللغة المكتشفة
    language_detected = models.CharField(max_length=20, blank=True)

    # صورة المنطقة المقروءة (مقطوعة من الورقة)
    region_image = models.ImageField(
        upload_to="processed/htr_regions/%Y/%m/",
        blank=True
    )

    # إحداثيات المنطقة
    region_coordinates = models.JSONField(
        null=True, blank=True,
        help_text='{"x": 100, "y": 500, "width": 600, "height": 150}'
    )

    # هل المنطقة فارغة (لم يكتب الطالب شيئاً)
    is_empty = models.BooleanField(default=True)

    # النموذج المستخدم
    model_used = models.CharField(max_length=100, blank=True)
    processing_time_ms = models.FloatField(default=0.0)

    class Meta(BaseModel.Meta):
        db_table = "htr_question_results"
        verbose_name = "نتيجة سؤال HTR"
        verbose_name_plural = "نتائج أسئلة HTR"
        ordering = ["question_number"]
        unique_together = [("sheet_result", "question_number")]

    def __str__(self):
        preview = self.extracted_text[:50] if self.extracted_text else "—فارغ—"
        return f"Q{self.question_number}: {preview} (conf={self.overall_confidence:.2f})"
