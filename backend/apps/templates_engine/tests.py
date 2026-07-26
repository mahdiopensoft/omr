import json
import hashlib
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from core.contracts import TemplateContract
from .builder import TemplateBuilderService
from .validator import TemplateValidatorService
from .models import ExamTemplate, TemplateVersion

User = get_user_model()

class TemplateEngineRigorousTests(APITestCase):
    """
    Enterprise-level test suite to rigorously verify Template Generation,
    Validation, API integrations, and version snapshotting.
    """

    def setUp(self):
        # Create user and authenticate
        self.user = User.objects.create_user(
            email="testowner@example.com",
            full_name="Dr. Test Owner",
            password="securepassword123",
            is_staff=True
        )
        self.client.force_authenticate(user=self.user)
        
        # Build a valid template using service for mock DB testing
        self.builder = TemplateBuilderService(paper_width_mm=210.0, paper_height_mm=297.0)
        self.valid_manifest = self.builder.build_template(template_id="EXAM_T1", num_mcq=30)
        
        # Create an initial template in database
        self.template_obj = ExamTemplate.objects.create(
            name="Midterm 2026",
            version="1.0",
            paper_width_mm=210.0,
            paper_height_mm=297.0,
            dpi=300,
            is_active=True,
            template_data=self.valid_manifest.model_dump(),
            created_by=self.user
        )

    def test_template_builder_geometry(self):
        """1. Rigorously tests the mathematical layout and geometry correctness."""
        num_mcq = 40
        template = self.builder.build_template(template_id="EXAM_MATH", num_mcq=num_mcq)
        
        # Check 4 corner fiducial marks
        self.assertEqual(len(template.fiducial_marks), 4)
        fiducial_ids = {f.id for f in template.fiducial_marks}
        self.assertEqual(fiducial_ids, {"TL", "TR", "BL", "BR"})
        
        # Verify MCQ question count
        self.assertEqual(len(template.mcq_questions), num_mcq)
        
        # Verify MCQ choice geometric regions (safe zone must be smaller, expanded must be larger)
        for q in template.mcq_questions:
            self.assertEqual(len(q.choices), 4)
            for c in q.choices:
                # safe region width must be less than bubble region width
                self.assertLess(c.safe_region.width_mm, c.bubble_region.width_mm)
                # expanded region width must be greater than bubble region width
                self.assertGreater(c.expanded_region.width_mm, c.bubble_region.width_mm)
                
                # Check coordinate offsets
                self.assertGreaterEqual(c.bubble_region.dx_mm, 0)
                self.assertGreaterEqual(c.bubble_region.dy_mm, 0)

    def test_template_validator_integrity(self):
        """2. Verifies Validator Service against failures, corrupt hashes, and tampering."""
        # A. Verify valid template passes
        self.assertTrue(TemplateValidatorService.validate(self.valid_manifest))
        
        # B. Corrupt the Hash (Simulate database tampering)
        corrupted_manifest = TemplateContract(**self.valid_manifest.model_dump())
        corrupted_manifest.template_hash = "fake_hash_123"
        with self.assertRaises(ValueError) as ctx:
            TemplateValidatorService.validate(corrupted_manifest)
        self.assertIn("Security Alert: Template Hash mismatch", str(ctx.exception))

        # C. Missing Fiducials (Simulate alignment corruption)
        corrupted_manifest_2 = TemplateContract(**self.valid_manifest.model_dump())
        corrupted_manifest_2.fiducial_marks = corrupted_manifest_2.fiducial_marks[:2]
        with self.assertRaises(ValueError) as ctx:
            TemplateValidatorService.validate(corrupted_manifest_2)
        self.assertIn("Template must have at least 4 fiducial marks", str(ctx.exception))

    def test_api_generation_endpoint(self):
        """3. Verifies backend on-the-fly REST endpoint generation."""
        url = reverse("templates_engine:examtemplate-generate")
        response = self.client.post(url, {"num_mcq": 25, "template_id": "TEST_API_GEN"})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data["template_id"], "TEST_API_GEN")
        self.assertEqual(len(data["mcq_questions"]), 25)
        self.assertIsNotNone(data["template_hash"])

    def test_api_validation_endpoint(self):
        """4. Verifies validate API endpoints on valid and invalid templates."""
        # A. Test valid template validation endpoint
        url_valid = reverse("templates_engine:examtemplate-validate", args=[self.template_obj.id])
        response_valid = self.client.post(url_valid)
        self.assertEqual(response_valid.status_code, status.HTTP_200_OK)
        self.assertTrue(response_valid.json()["success"])
        
        # Update database template object to invalid data
        self.template_obj.template_data["template_hash"] = "tampered_hash"
        self.template_obj.save()
        
        # B. Test invalid template validation endpoint (should catch hash mismatch)
        response_invalid = self.client.post(url_valid)
        self.assertEqual(response_invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response_invalid.json()["success"])
        self.assertIn("Hash mismatch", response_invalid.json()["issues"][0])

    def test_api_versioning_endpoint(self):
        """5. Verifies template versioning and change-log snapshoting."""
        url = reverse("templates_engine:examtemplate-create-version", args=[self.template_obj.id])
        response = self.client.post(url, {"notes": "Release Candidate 1"})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.json()["success"])
        
        # Verify db snapshot exists
        self.assertEqual(TemplateVersion.objects.filter(template=self.template_obj).count(), 1)
        version_obj = TemplateVersion.objects.first()
        self.assertEqual(version_obj.change_notes, "Release Candidate 1")
        self.assertEqual(version_obj.template_data_snapshot["template_hash"], self.template_obj.template_data["template_hash"])
