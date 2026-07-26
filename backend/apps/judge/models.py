"""
LLM Judge Models — التقييم الدلالي للإجابات المقالية.

يستخدم نموذج لغوي (LLM) كـ "قاضٍ" لتقييم إجابة الطالب
بناءً على الـ Rubric (معايير التصحيح).

Pipeline (من pl.md):
  Student Answer (extracted text from HTR)
       ↓
  Rubric Engine (criteria decomposition)
       ↓
  LLM Judge (Question + Rubric + Student Answer → JSON)
       ↓
  Confidence Score + Consistency Check
       ↓
  Human Review Queue (if needed)
       ↓
  Final Grade

Provider Pattern:
  JudgeEngine
  ├── QwenJudge (Qwen2.5-7B)
  ├── LlamaJudge (Llama-3-8B-Instruct)
  └── FutureJudge
"""

from django.db import models
from core.mixins import BaseModel


class JudgeSheetResult(BaseModel):
    """نتيجة التقييم اللغوي لورقة كاملة."""

    submission = models.OneToOneField(
        "submissions.Submission",
        on_delete=models.CASCADE,
        related_name="judge_detail"
    )

    status = models.CharField(max_length=20, default="success")
    confidence = models.FloatField(default=0.0)

    total_questions_evaluated = models.PositiveIntegerField(default=0)
    total_essay_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    total_essay_max = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    provider_used = models.CharField(max_length=50, default="qwen")
    processing_time_ms = models.FloatField(default=0.0)

    class Meta(BaseModel.Meta):
        db_table = "judge_sheet_results"
        verbose_name = "نتيجة التقييم اللغوي"
        verbose_name_plural = "نتائج التقييم اللغوي"

    def __str__(self):
        return f"Judge [{self.total_essay_score}/{self.total_essay_max}] — {self.submission_id}"


class JudgeQuestionResult(BaseModel):
    """
    نتيجة التقييم لسؤال مقالي واحد.

    يخزن:
    - الدرجة الإجمالية
    - درجة كل معيار (criterion) من الـ Rubric
    - تبرير الدرجة (reasoning)
    - الـ prompt المستخدم (للتدقيق)
    """

    sheet_result = models.ForeignKey(
        JudgeSheetResult,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    question_number = models.PositiveIntegerField()

    # الدرجة
    score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # درجات المعايير (من Rubric Engine)
    criteria_scores = models.JSONField(
        default=dict,
        help_text='{"definition": 2, "reason": 2, "example": 0}'
    )

    # تبرير الدرجة — حاسم للـ Auditability
    reasoning = models.TextField(
        blank=True,
        help_text="شرح LLM لسبب هذه الدرجة"
    )

    # بيانات الإدخال (للتدقيق الكامل)
    question_text = models.TextField(blank=True)
    reference_answer = models.TextField(blank=True)
    student_answer = models.TextField(blank=True)
    rubric_used = models.JSONField(null=True, blank=True)

    # الـ Prompt الكامل (للتكرار والتحقق)
    prompt_sent = models.TextField(blank=True)
    raw_llm_response = models.TextField(blank=True)

    confidence = models.FloatField(default=0.0)
    model_used = models.CharField(max_length=100, blank=True)
    processing_time_ms = models.FloatField(default=0.0)

    class Meta(BaseModel.Meta):
        db_table = "judge_question_results"
        verbose_name = "نتيجة تقييم سؤال"
        verbose_name_plural = "نتائج تقييم الأسئلة"
        ordering = ["question_number"]
        unique_together = [("sheet_result", "question_number")]

    def __str__(self):
        return f"Q{self.question_number}: {self.score}/{self.max_score} (conf={self.confidence:.2f})"
