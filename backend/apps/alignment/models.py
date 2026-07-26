"""
Alignment Engine Models — تصحيح الميلان والمنظور.

هذا المحرك يأخذ صورة الورقة الممسوحة ويقوم بـ:
1. اكتشاف نقاط الارتكاز (Fiducial Marks)
2. حساب مصفوفة التحويل (Homography Matrix)
3. تصحيح المنظور (Perspective Transform)
4. إخراج صورة مطابقة للقالب الرقمي بنسبة 100%

هذا أول محرك في خط الأنابيب وفشله يعني إيقاف كامل المعالجة.
"""

from django.db import models
from core.mixins import BaseModel


class AlignmentResult(BaseModel):
    """
    نتيجة محاذاة ورقة واحدة.
    يحتفظ بالصورة الأصلية والمعدلة ومصفوفة التحويل.
    """

    class Status(models.TextChoices):
        SUCCESS = "success", "ناجح"
        PARTIAL = "partial", "جزئي — بعض النقاط مفقودة"
        FAILED = "failed", "فاشل — لم يتم اكتشاف نقاط كافية"

    submission = models.OneToOneField(
        "submissions.Submission",
        on_delete=models.CASCADE,
        related_name="alignment_detail"
    )

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.FAILED)
    confidence = models.FloatField(default=0.0)

    # الصورة المعدلة بعد التصحيح الهندسي
    aligned_image = models.ImageField(
        upload_to="processed/aligned/%Y/%m/",
        blank=True
    )

    # مصفوفة التحويل الهندسي (3x3 Homography)
    homography_matrix = models.JSONField(
        null=True, blank=True,
        help_text="3x3 perspective transformation matrix"
    )

    # معلومات التصحيح
    rotation_angle = models.FloatField(default=0.0, help_text="الزاوية بالدرجات")
    scale_factor = models.FloatField(default=1.0, help_text="معامل التكبير/التصغير")
    skew_detected = models.BooleanField(default=False)

    # نقاط الارتكاز المكتشفة
    fiducials_expected = models.PositiveSmallIntegerField(default=4)
    fiducials_detected = models.PositiveSmallIntegerField(default=0)
    fiducials_positions = models.JSONField(
        null=True, blank=True,
        help_text='[{"id": "top_left", "x": 50, "y": 50, "detected": true}, ...]'
    )

    # Provider المستخدم
    provider_used = models.CharField(max_length=50, default="opencv")

    # توقيت المعالجة
    processing_time_ms = models.FloatField(default=0.0)

    class Meta(BaseModel.Meta):
        db_table = "alignment_results"
        verbose_name = "نتيجة محاذاة"
        verbose_name_plural = "نتائج المحاذاة"

    def __str__(self):
        return f"Alignment [{self.status}] — conf={self.confidence:.2f} — {self.submission_id}"
