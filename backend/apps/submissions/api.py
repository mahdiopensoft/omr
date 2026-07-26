"""
Submissions API — upload papers, manage batches, trigger pipeline.
"""

from rest_framework import serializers, viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from .models import Submission, SubmissionBatch


# ── Serializers ──

class SubmissionSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True, default="")
    exam_name = serializers.CharField(source="exam.name", read_only=True)

    class Meta:
        model = Submission
        fields = [
            "id", "batch", "exam", "exam_name", "student", "student_name",
            "original_image", "aligned_image", "status", "current_engine",
            "mcq_score", "essay_score", "total_score", "overall_confidence",
            "processing_time_ms", "error_message",
            "created_at", "processing_started_at", "processing_completed_at"
        ]
        read_only_fields = [
            "id", "aligned_image", "status", "current_engine",
            "mcq_score", "essay_score", "total_score", "overall_confidence",
            "processing_time_ms", "processing_started_at", "processing_completed_at",
            "created_at"
        ]


class SubmissionDetailSerializer(SubmissionSerializer):
    """Includes engine results for detailed view."""
    class Meta(SubmissionSerializer.Meta):
        fields = SubmissionSerializer.Meta.fields + [
            "alignment_result", "layout_result", "omr_result",
            "htr_result", "verification_result", "judge_result",
            "confidence_result"
        ]


class SubmissionBatchSerializer(serializers.ModelSerializer):
    exam_name = serializers.CharField(source="exam.name", read_only=True)
    uploaded_by_name = serializers.CharField(source="uploaded_by.full_name", read_only=True, default="")

    class Meta:
        model = SubmissionBatch
        fields = [
            "id", "name", "exam", "exam_name", "uploaded_by_name",
            "total_papers", "processed_papers", "failed_papers",
            "status", "notes", "created_at"
        ]
        read_only_fields = ["id", "total_papers", "processed_papers", "failed_papers", "status", "created_at"]


# ── Views ──

class SubmissionBatchViewSet(viewsets.ModelViewSet):
    queryset = SubmissionBatch.objects.select_related("exam", "uploaded_by").all()
    serializer_class = SubmissionBatchSerializer
    filterset_fields = ["exam", "status"]
    search_fields = ["name"]

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)

    @action(detail=True, methods=["post"], url_path="process")
    def process_batch(self, request, pk=None):
        """Trigger pipeline processing for all papers in this batch."""
        batch = self.get_object()
        from apps.pipeline.tasks import process_batch_task
        process_batch_task.delay(str(batch.id))
        return Response({"success": True, "message": f"Batch {batch.name} queued for processing"})


class SubmissionViewSet(viewsets.ModelViewSet):
    queryset = Submission.objects.select_related("exam", "student", "batch").all()
    parser_classes = [MultiPartParser, FormParser]
    filterset_fields = ["exam", "student", "status", "batch"]
    search_fields = ["student__full_name", "student__student_number"]
    ordering_fields = ["created_at", "total_score", "overall_confidence"]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return SubmissionDetailSerializer
        return SubmissionSerializer

    @action(detail=True, methods=["post"], url_path="process")
    def process_paper(self, request, pk=None):
        """Trigger pipeline processing for a single paper."""
        submission = self.get_object()
        from apps.pipeline.tasks import process_paper_task
        process_paper_task.delay(str(submission.id))
        return Response({"success": True, "message": "Paper queued for processing"})

    @action(detail=False, methods=["post"], url_path="bulk-upload")
    def bulk_upload(self, request):
        """Upload multiple papers at once for an exam."""
        exam_id = request.data.get("exam")
        batch_name = request.data.get("batch_name", "Batch Upload")
        files = request.FILES.getlist("papers")

        if not exam_id or not files:
            return Response(
                {"error": "exam and papers files are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        batch = SubmissionBatch.objects.create(
            name=batch_name,
            exam_id=exam_id,
            uploaded_by=request.user,
            total_papers=len(files),
        )

        submissions = []
        for f in files:
            sub = Submission.objects.create(
                batch=batch,
                exam_id=exam_id,
                original_image=f,
                status="pending",
            )
            submissions.append(sub)

        # Trigger pipeline processing automatically
        from apps.pipeline.tasks import process_batch_task
        process_batch_task.delay(str(batch.id))

        return Response({
            "success": True,
            "batch_id": str(batch.id),
            "papers_uploaded": len(submissions),
        }, status=status.HTTP_201_CREATED)
