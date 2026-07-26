import os
import cv2
import numpy as np
import tempfile
import json
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from apps.academics.models import Department, Course, Exam, Student, AnswerKey
from apps.templates_engine.models import ExamTemplate
from apps.templates_engine.builder import TemplateBuilderService
from apps.submissions.models import Submission, SubmissionBatch
from apps.pipeline.orchestrator import PipelineOrchestrator

User = get_user_model()

class OMRPipelineIntegrationTests(TestCase):
    """
    Rigorously test the Alignment + Layout + OMR grading pipeline.
    Generates synthetic A4 scans (flat and rotated) and asserts 100% accuracy.
    """

    def setUp(self):
        # 1. Setup User and Academics
        self.user = User.objects.create_user(
            email="omrtest@example.com",
            full_name="OMR Inspector",
            password="securepassword123",
            is_staff=True
        )
        self.dept = Department.objects.create(name="Computer Science", code="CS")
        self.course = Course.objects.create(name="Computer Vision 101", code="CS101", department=self.dept)
        
        # 2. Build A4 Template Manifest (10 questions)
        self.template_builder = TemplateBuilderService(paper_width_mm=210.0, paper_height_mm=297.0)
        self.template_manifest = self.template_builder.build_template(template_id="EXAM_OMR_TEST", num_mcq=10)
        
        self.template_obj = ExamTemplate.objects.create(
            name="OMR Test Template",
            version="1.0",
            paper_width_mm=210.0,
            paper_height_mm=297.0,
            dpi=300,
            is_active=True,
            template_data=self.template_manifest.model_dump(),
            created_by=self.user
        )

        self.exam = Exam.objects.create(
            name="Midterm OMR Exam",
            course=self.course,
            exam_type=Exam.ExamType.MIDTERM,
            template=self.template_obj,
            exam_date="2026-06-13",
            total_marks=10.0,
            passing_marks=5.0,
            created_by=self.user
        )

        # 3. Create Answer Key (1: A, 2: B, 3: C, 4: D, 5: A, 6: B, 7: C, 8: D, 9: A, 10: B)
        self.answers = {
            "1": "A", "2": "B", "3": "C", "4": "D",
            "5": "A", "6": "B", "7": "C", "8": "D",
            "9": "A", "10": "B"
        }
        
        self.answer_key = AnswerKey.objects.create(
            exam=self.exam,
            mcq_answers=self.answers,
            mcq_marks_per_question=1.0,
            essay_rubrics=[]
        )

        # 4. Setup Student
        self.student = Student.objects.create(
            student_number="STU1001",
            full_name="Mahdi OMR Tester",
            department=self.dept
        )

        # Create media directory for test files if it doesn't exist
        os.makedirs(os.path.join(tempfile.gettempdir(), "omr_test_runs"), exist_ok=True)

    def _mm_to_px(self, mm: float, dpi: int = 300) -> int:
        return int(mm * (dpi / 25.4))

    def _generate_synthetic_bubble_sheet(
        self, answers_to_fill: dict, rotation_angle: float = 0.0,
        missing_corner: str = None, shadow_gradient: bool = False,
        ambiguous_marks: dict = None
    ) -> str:
        """
        Generates a synthetic A4 scanned image (300 DPI: 2480x3508 pixels)
        with support for:
        - Skew (rotation)
        - Missing corner (reconstruction test)
        - Shadow gradient (contrast enhancement test)
        - Ambiguous/erased/crossed markings (AI OMR verification test)
        """
        dpi = 300
        w_px = self._mm_to_px(210.0, dpi)
        h_px = self._mm_to_px(297.0, dpi)

        # Create white background
        img = np.ones((h_px, w_px, 3), dtype=np.uint8) * 255

        # 1. Draw corner fiducial marks
        fiducials_mm = {
            "TL": (10.0, 10.0),
            "TR": (192.0, 10.0),
            "BL": (10.0, 279.0),
            "BR": (192.0, 279.0),
        }
        
        size_px = self._mm_to_px(8.0, dpi)
        for name, (x_mm, y_mm) in fiducials_mm.items():
            if name == missing_corner:
                continue  # Skip drawing the specified corner to test reconstruction
            px = self._mm_to_px(x_mm, dpi)
            py = self._mm_to_px(y_mm, dpi)
            cv2.rectangle(img, (px, py), (px + size_px, py + size_px), (0, 0, 0), thickness=-1)

        # 2. Draw MCQ Bubbles
        ambiguous_marks = ambiguous_marks or {}
        for q in self.template_manifest.mcq_questions:
            q_id = str(q.question_id)
            target_choice = answers_to_fill.get(q_id)
            q_ambig = ambiguous_marks.get(q_id, {})

            for choice in q.choices:
                reg = choice.bubble_region
                c_x = self._mm_to_px(reg.dx_mm + reg.width_mm / 2.0, dpi)
                c_y = self._mm_to_px(reg.dy_mm + reg.height_mm / 2.0, dpi)
                r_px = self._mm_to_px(reg.width_mm / 2.0, dpi)

                # Draw bubble outline
                cv2.circle(img, (c_x, c_y), r_px, (0, 0, 0), thickness=2)

                # Draw fill state based on type
                if choice.choice == target_choice:
                    # Normal filled
                    safe_r_px = self._mm_to_px(choice.safe_region.width_mm / 2.0, dpi)
                    cv2.circle(img, (c_x, c_y), safe_r_px, (0, 0, 0), thickness=-1)
                elif choice.choice in q_ambig:
                    fill_type = q_ambig[choice.choice]
                    safe_r_px = self._mm_to_px(choice.safe_region.width_mm / 2.0, dpi)
                    
                    if fill_type == "light_filled":
                        # Light fill: grey color (around 140 value)
                        cv2.circle(img, (c_x, c_y), safe_r_px, (140, 140, 140), thickness=-1)
                    elif fill_type == "erased":
                        # Erased bubble: faint circular smudge with white streak erasure
                        cv2.circle(img, (c_x, c_y), safe_r_px, (180, 180, 180), thickness=-1)
                        cv2.line(img, (c_x - r_px, c_y - r_px), (c_x + r_px, c_y + r_px), (255, 255, 255), thickness=4)
                        cv2.line(img, (c_x - r_px, c_y + r_px), (c_x + r_px, c_y - r_px), (255, 255, 255), thickness=4)
                    elif fill_type == "crossed":
                        # Crossed out: draw an X mark over the bubble
                        cv2.line(img, (c_x - r_px, c_y - r_px), (c_x + r_px, c_y + r_px), (0, 0, 0), thickness=3)
                        cv2.line(img, (c_x - r_px, c_y + r_px), (c_x + r_px, c_y - r_px), (0, 0, 0), thickness=3)

        # 3. Apply shadow gradient if requested
        if shadow_gradient:
            # Create a linear shadow gradient from top-left (darker) to bottom-right (lighter)
            shadow = np.zeros((h_px, w_px), dtype=np.uint8)
            for y in range(h_px):
                val = int(100 * (1.0 - (y / h_px)))  # Max shadow reduction is 100 gray value
                shadow[y, :] = val
            shadow_3d = cv2.merge([shadow, shadow, shadow])
            # Subtract shadow from image and clip
            img = cv2.subtract(img, shadow_3d)

        # 4. Apply rotation if requested (skew correction test)
        if abs(rotation_angle) > 0.001:
            center = (w_px // 2, h_px // 2)
            M = cv2.getRotationMatrix2D(center, rotation_angle, 1.0)
            img = cv2.warpAffine(img, M, (w_px, h_px), borderValue=(255, 255, 255))

        # Save to disk
        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, f"synthetic_scan_{np.random.randint(10000)}.png")
        cv2.imwrite(file_path, img)
        return file_path

    def test_pipeline_perfect_grades_flat_page(self):
        """
        Generates a perfectly aligned bubble sheet with 100% correct answers.
        """
        image_path = self._generate_synthetic_bubble_sheet(self.answers, rotation_angle=0.0)

        with open(image_path, "rb") as f:
            submission = Submission.objects.create(
                exam=self.exam,
                student=self.student,
                original_image=SimpleUploadedFile(name="submission_flat.png", content=f.read(), content_type="image/png")
            )

        orchestrator = PipelineOrchestrator()
        result = orchestrator.run(submission)
        submission.refresh_from_db()

        if os.path.exists(image_path):
            os.remove(image_path)

        # Assertions
        self.assertEqual(float(submission.mcq_score), 10.0)
        self.assertEqual(float(submission.total_score), 10.0)
        self.assertGreaterEqual(submission.overall_confidence, 0.90)

    def test_pipeline_rotation_skew_correction(self):
        """
        Generates a rotated (skewed by 2.5 degrees) bubble sheet scan.
        """
        image_path = self._generate_synthetic_bubble_sheet(self.answers, rotation_angle=2.5)

        with open(image_path, "rb") as f:
            submission = Submission.objects.create(
                exam=self.exam,
                student=self.student,
                original_image=SimpleUploadedFile(name="submission_skewed.png", content=f.read(), content_type="image/png")
            )

        orchestrator = PipelineOrchestrator()
        result = orchestrator.run(submission)
        submission.refresh_from_db()

        if os.path.exists(image_path):
            os.remove(image_path)

        self.assertEqual(float(submission.mcq_score), 10.0)
        self.assertEqual(float(submission.total_score), 10.0)
        
        rotation_detected = submission.alignment_result.get("data", {}).get("rotation_angle", 0.0)
        self.assertAlmostEqual(abs(rotation_detected), 2.5, delta=0.5)

    def test_pipeline_missing_corner_reconstruction(self):
        """
        Generates a rotated sheet missing the Bottom-Right corner mark.
        The system must reconstruct it mathematically, perform homography, and grade correctly.
        """
        image_path = self._generate_synthetic_bubble_sheet(self.answers, rotation_angle=1.5, missing_corner="BR")

        with open(image_path, "rb") as f:
            submission = Submission.objects.create(
                exam=self.exam,
                student=self.student,
                original_image=SimpleUploadedFile(name="submission_missing_corner.png", content=f.read(), content_type="image/png")
            )

        orchestrator = PipelineOrchestrator()
        result = orchestrator.run(submission)
        submission.refresh_from_db()

        if os.path.exists(image_path):
            os.remove(image_path)

        # Reconstructed successfully and scored 10/10 MCQ
        self.assertEqual(float(submission.mcq_score), 10.0)
        self.assertEqual(float(submission.total_score), 10.0)
        self.assertEqual(submission.alignment_result.get("status"), "success")

    def test_pipeline_low_contrast_shadow_equalization(self):
        """
        Generates a sheet with a heavy shadow gradient.
        CLAHE contrast equalization must recover the markers and bubbles to grade 10/10.
        """
        image_path = self._generate_synthetic_bubble_sheet(self.answers, rotation_angle=0.0, shadow_gradient=True)

        with open(image_path, "rb") as f:
            submission = Submission.objects.create(
                exam=self.exam,
                student=self.student,
                original_image=SimpleUploadedFile(name="submission_shadow.png", content=f.read(), content_type="image/png")
            )

        orchestrator = PipelineOrchestrator()
        result = orchestrator.run(submission)
        submission.refresh_from_db()

        if os.path.exists(image_path):
            os.remove(image_path)

        self.assertEqual(float(submission.mcq_score), 10.0)
        self.assertEqual(float(submission.total_score), 10.0)

    def test_pipeline_ai_resolved_ambiguity(self):
        """
        Simulates ambiguous, erased, and crossed marks on a sheet.
        - Q1 has choice A light filled (55% darkness) and choice B erased.
          AI verifier must resolve choice A as the intended filled choice.
        """
        # We fill Q1: A (but lightly) and erase Q1: B
        answers = self.answers.copy()
        answers["1"] = None  # Handled by ambiguous_marks instead
        
        ambiguous_marks = {
            "1": {"A": "light_filled", "B": "erased"}
        }

        image_path = self._generate_synthetic_bubble_sheet(
            answers, rotation_angle=0.0, ambiguous_marks=ambiguous_marks
        )

        with open(image_path, "rb") as f:
            submission = Submission.objects.create(
                exam=self.exam,
                student=self.student,
                original_image=SimpleUploadedFile(name="submission_ai.png", content=f.read(), content_type="image/png")
            )

        orchestrator = PipelineOrchestrator()
        result = orchestrator.run(submission)
        submission.refresh_from_db()

        if os.path.exists(image_path):
            os.remove(image_path)

        # AI verifier should resolve Q1 to choice A, which matches answer key for Q1 ("1": "A")
        # Making total MCQ score 10/10!
        print("DEBUG AI SUBMISSION MCQ SCORE:", submission.mcq_score)
        print("DEBUG AI SUBMISSION OMR RESULT:", json.dumps(submission.omr_result, indent=2))
        
        self.assertEqual(float(submission.mcq_score), 10.0)
        self.assertEqual(float(submission.total_score), 10.0)
        
        q1_res = submission.omr_result.get("data", {}).get("questions", [])[0]
        self.assertEqual(q1_res["marked_choice"], "A")
        self.assertEqual(q1_res["bubble_state"], "filled")  # Resolved from ambiguous to filled by AI
        self.assertTrue(q1_res["is_correct"])
