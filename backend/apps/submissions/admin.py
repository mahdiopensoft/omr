from django.contrib import admin
from .models import Submission, SubmissionBatch


@admin.register(SubmissionBatch)
class SubmissionBatchAdmin(admin.ModelAdmin):
    list_display = ["name", "exam", "status", "total_papers", "processed_papers", "failed_papers", "created_at"]
    list_filter = ["status"]


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ["id", "exam", "student", "status", "current_engine", "total_score", "overall_confidence", "created_at"]
    list_filter = ["status", "current_engine", "exam"]
    search_fields = ["student__full_name", "student__student_number"]
    readonly_fields = [
        "alignment_result", "layout_result", "omr_result",
        "htr_result", "verification_result", "judge_result",
        "confidence_result"
    ]
