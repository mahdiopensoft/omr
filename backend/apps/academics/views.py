"""
Academics views — CRUD for departments, courses, students, exams.
"""

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from .models import Department, Course, Student, Exam, AnswerKey
from .serializers import (
    DepartmentSerializer, CourseSerializer, StudentSerializer,
    ExamListSerializer, ExamDetailSerializer, AnswerKeySerializer
)


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    search_fields = ["name", "code"]
    ordering_fields = ["name", "created_at"]


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.select_related("department", "teacher").all()
    serializer_class = CourseSerializer
    filterset_fields = ["department"]
    search_fields = ["name", "code"]


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.select_related("department").all()
    serializer_class = StudentSerializer
    filterset_fields = ["department", "level", "is_active"]
    search_fields = ["full_name", "student_number", "email"]
    ordering_fields = ["full_name", "student_number", "created_at"]


class ExamViewSet(viewsets.ModelViewSet):
    queryset = Exam.objects.select_related("course", "template", "created_by").all()
    filterset_fields = ["course", "exam_type", "is_published"]
    search_fields = ["name"]
    ordering_fields = ["exam_date", "created_at"]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ExamDetailSerializer
        return ExamListSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"], url_path="answer-key")
    def set_answer_key(self, request, pk=None):
        """Create or update the answer key for an exam."""
        exam = self.get_object()
        serializer = AnswerKeySerializer(data={**request.data, "exam": exam.id})

        if hasattr(exam, "answer_key"):
            serializer = AnswerKeySerializer(exam.answer_key, data=request.data, partial=True)

        serializer.is_valid(raise_exception=True)
        serializer.save(exam=exam)
        return Response({"success": True, "data": serializer.data})
