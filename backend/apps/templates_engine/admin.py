from django.contrib import admin
from .models import ExamTemplate, TemplateVersion


@admin.register(ExamTemplate)
class ExamTemplateAdmin(admin.ModelAdmin):
    list_display = ["name", "version", "is_active", "is_validated", "total_mcq_count", "total_essay_count", "created_at"]
    list_filter = ["is_active", "is_validated"]
    search_fields = ["name"]


@admin.register(TemplateVersion)
class TemplateVersionAdmin(admin.ModelAdmin):
    list_display = ["template", "version", "created_at"]
