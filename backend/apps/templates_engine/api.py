"""
Template Engine serializers + views + URLs.
"""

from rest_framework import serializers, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from core.contracts import TemplateContract
from .models import ExamTemplate, TemplateVersion
from .builder import TemplateBuilderService
from .validator import TemplateValidatorService


# ── Serializers ──

class ExamTemplateListSerializer(serializers.ModelSerializer):
    total_mcq = serializers.IntegerField(source="total_mcq_count", read_only=True)
    total_essay = serializers.IntegerField(source="total_essay_count", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default="")

    class Meta:
        model = ExamTemplate
        fields = [
            "id", "name", "version", "description",
            "paper_width_mm", "paper_height_mm", "dpi",
            "is_active", "is_validated", "total_mcq", "total_essay",
            "created_by_name", "created_at", "updated_at"
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class ExamTemplateDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamTemplate
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]


class TemplateVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TemplateVersion
        fields = ["id", "template", "version", "template_data_snapshot", "change_notes", "created_at"]
        read_only_fields = ["id", "created_at"]


# ── Views ──

class ExamTemplateViewSet(viewsets.ModelViewSet):
    queryset = ExamTemplate.objects.all()
    filterset_fields = ["is_active", "is_validated"]
    search_fields = ["name", "description"]

    def get_serializer_class(self):
        if self.action in ["retrieve", "create", "update", "partial_update"]:
            return ExamTemplateDetailSerializer
        return ExamTemplateListSerializer

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        self._calculate_hash_and_validate(instance)

    def perform_update(self, serializer):
        instance = serializer.save()
        self._calculate_hash_and_validate(instance)

    def _calculate_hash_and_validate(self, instance):
        """Helper to calculate SHA-256 hash and validate the template data."""
        if not instance.template_data:
            return
            
        try:
            contract = TemplateContract(**instance.template_data)
            
            # Auto-calculate hash if missing
            if not contract.template_hash:
                import hashlib
                dump = contract.model_dump_json(exclude={"template_hash"}, indent=2)
                contract.template_hash = hashlib.sha256(dump.encode('utf-8')).hexdigest()
                instance.template_data = contract.model_dump()
                instance.save(update_fields=["template_data"])

            # Validate
            TemplateValidatorService.validate(contract)
            instance.is_validated = True
            instance.save(update_fields=["is_validated"])
        except Exception:
            instance.is_validated = False
            instance.save(update_fields=["is_validated"])

    @action(detail=True, methods=["post"])
    def validate(self, request, pk=None):
        """Validate template data (check fiducials, no overlaps, integrity, etc.)."""
        template = self.get_object()
        if not template.template_data:
            return Response({"success": False, "issues": ["No template data provided"]}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            contract = TemplateContract(**template.template_data)
            TemplateValidatorService.validate(contract)
            template.is_validated = True
            template.save(update_fields=["is_validated", "updated_at"])
            return Response({"success": True, "message": "Template is valid"})
        except Exception as e:
            template.is_validated = False
            template.save(update_fields=["is_validated", "updated_at"])
            return Response({"success": False, "issues": [str(e)]}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=["post"])
    def generate(self, request):
        """Generate a geometric template manifest on-the-fly without saving it yet."""
        num_mcq = request.data.get("num_mcq")
        if num_mcq is None:
            return Response({"error": "num_mcq is required"}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            num_mcq = int(num_mcq)
        except ValueError:
            return Response({"error": "num_mcq must be an integer"}, status=status.HTTP_400_BAD_REQUEST)
            
        choices_count = request.data.get("choices_count", 4)
        try:
            choices_count = int(choices_count)
        except ValueError:
            choices_count = 4
            
        template_id = request.data.get("template_id", "TEMP_" + str(num_mcq))
        paper_width = float(request.data.get("paper_width_mm", 210.0))
        paper_height = float(request.data.get("paper_height_mm", 297.0))
        
        builder = TemplateBuilderService(paper_width_mm=paper_width, paper_height_mm=paper_height)
        template_contract = builder.build_template(template_id=template_id, num_mcq=num_mcq, choices_count=choices_count)
        
        return Response(template_contract.model_dump())

    @action(detail=True, methods=["post"], url_path="create-version")
    def create_version(self, request, pk=None):
        """Snapshot current template as a new version."""
        template = self.get_object()
        version = TemplateVersion.objects.create(
            template=template,
            version=template.version,
            template_data_snapshot=template.template_data,
            change_notes=request.data.get("notes", ""),
            created_by=request.user,
        )
        return Response({"success": True, "data": TemplateVersionSerializer(version).data})
