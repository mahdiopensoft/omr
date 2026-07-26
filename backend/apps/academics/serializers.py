"""
Academics serializers for API.
"""

from rest_framework import serializers
from .models import Department, Course, Student, Exam, AnswerKey


class DepartmentSerializer(serializers.ModelSerializer):
    courses_count = serializers.IntegerField(source="courses.count", read_only=True)
    students_count = serializers.IntegerField(source="students.count", read_only=True)

    class Meta:
        model = Department
        fields = ["id", "name", "code", "description", "courses_count", "students_count", "created_at"]
        read_only_fields = ["id", "created_at"]


class CourseSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True, default="")

    class Meta:
        model = Course
        fields = ["id", "name", "code", "department", "department_name", "teacher", "teacher_name", "description", "created_at"]
        read_only_fields = ["id", "created_at"]


class StudentSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Student
        fields = ["id", "student_number", "full_name", "department", "department_name", "email", "phone", "level", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class AnswerKeySerializer(serializers.ModelSerializer):
    class Meta:
        model = AnswerKey
        fields = ["id", "exam", "mcq_answers", "mcq_marks_per_question", "essay_rubrics", "created_at"]
        read_only_fields = ["id", "created_at"]


class ExamListSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source="course.name", read_only=True)
    course_code = serializers.CharField(source="course.code", read_only=True)
    has_answer_key = serializers.SerializerMethodField()
    has_template = serializers.BooleanField(source="template_id", read_only=True)

    class Meta:
        model = Exam
        fields = [
            "id", "name", "course", "course_name", "course_code", "exam_type",
            "exam_date", "duration_minutes", "total_marks", "passing_marks",
            "is_published", "has_answer_key", "has_template", "created_at"
        ]
        read_only_fields = ["id", "created_at"]

    def get_has_answer_key(self, obj):
        return hasattr(obj, "answer_key")


class ExamDetailSerializer(ExamListSerializer):
    answer_key = AnswerKeySerializer(read_only=True)

    class Meta(ExamListSerializer.Meta):
        fields = ExamListSerializer.Meta.fields + ["answer_key", "template", "created_by"]
