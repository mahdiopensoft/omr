from django.contrib import admin
from .models import Department, Course, Student, Exam, AnswerKey


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "created_at"]
    search_fields = ["name", "code"]


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "department", "teacher", "created_at"]
    list_filter = ["department"]
    search_fields = ["name", "code"]


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ["student_number", "full_name", "department", "level", "is_active"]
    list_filter = ["department", "level", "is_active"]
    search_fields = ["student_number", "full_name", "email"]


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ["name", "course", "exam_type", "exam_date", "total_marks", "is_published"]
    list_filter = ["exam_type", "is_published", "course__department"]
    search_fields = ["name"]
    date_hierarchy = "exam_date"


@admin.register(AnswerKey)
class AnswerKeyAdmin(admin.ModelAdmin):
    list_display = ["exam", "mcq_marks_per_question", "created_at"]
