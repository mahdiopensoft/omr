"""
Verification Engine Provider — فحص تناسق البيانات.

Checks performed:
  1. Barcode Verification — هل الباركود مقروء ومطابق للطالب؟
  2. Template Match — هل القالب المكتشف يطابق القالب المسجل؟
  3. Question Count — هل عدد الأسئلة المكتشفة = المتوقعة؟
  4. Student ID Verification — هل رقم الطالب موجود في قاعدة البيانات؟
  5. Duplicate Check — هل هناك ورقة سابقة لنفس الطالب في نفس الاختبار؟
"""

import logging

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.verification")


class DataVerificationEngine(BaseEngine):
    """
    Verifies data consistency and integrity across engine outputs.
    """

    @property
    def engine_name(self) -> str:
        return "verification"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Run all verification checks.

        Args:
            input_data: Combined outputs from previous engines
            context: Template + answer key + exam metadata
        """
        checks = []
        template = (context or {}).get("template", {})

        # Check 1: Barcode
        layout_data = input_data.get("layout_result", {})
        barcode_check = self._check_barcode(layout_data)
        checks.append(barcode_check)

        # Check 2: Template match
        template_check = self._check_template_match(layout_data, template)
        checks.append(template_check)

        # Check 3: Question count
        omr_data = input_data.get("omr_result", {})
        qcount_check = self._check_question_count(omr_data, template)
        checks.append(qcount_check)

        # Check 4: Student exists
        student_check = self._check_student_exists(layout_data, context)
        checks.append(student_check)

        # Check 5: Duplicate submission
        duplicate_check = self._check_duplicate(layout_data, context)
        checks.append(duplicate_check)

        # Aggregate
        passed = sum(1 for c in checks if c["status"] == "passed")
        total = len(checks)
        issues = [c for c in checks if c["status"] != "passed"]

        # Overall status
        if passed == total:
            status = "passed"
            confidence = 1.0
        elif passed >= total - 1:
            status = "warning"
            confidence = 0.7
        else:
            status = "failed"
            confidence = max(0.0, passed / total)

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=round(confidence, 4),
            data={
                "verification_status": status,
                "checks_passed": passed,
                "checks_total": total,
                "checks": checks,
                "issues": [c["reason"] for c in issues],
            },
            provider_used="data_verification",
        )

    def _check_barcode(self, layout_data: dict) -> dict:
        """Check if barcode was successfully read."""
        barcode = layout_data.get("barcode_value", "")
        if barcode:
            return {
                "check": "barcode_readable",
                "status": "passed",
                "reason": f"Barcode read: {barcode}",
            }
        return {
            "check": "barcode_readable",
            "status": "failed",
            "reason": "Barcode could not be read — manual student identification required",
        }

    def _check_template_match(self, layout_data: dict, template: dict) -> dict:
        """Check if detected template matches the expected one."""
        detected_id = layout_data.get("template_id")
        expected_id = template.get("template_id")

        if not expected_id:
            return {
                "check": "template_match",
                "status": "skipped",
                "reason": "No template ID configured for comparison",
            }

        if detected_id == expected_id:
            return {
                "check": "template_match",
                "status": "passed",
                "reason": f"Template matches: {expected_id}",
            }

        return {
            "check": "template_match",
            "status": "warning",
            "reason": f"Template mismatch: expected={expected_id}, detected={detected_id}",
        }

    def _check_question_count(self, omr_data: dict, template: dict) -> dict:
        """Check if detected question count matches template."""
        expected = len(template.get("mcq_questions", []))
        detected = omr_data.get("total_questions", 0)

        if expected == 0:
            return {
                "check": "question_count",
                "status": "skipped",
                "reason": "No MCQ questions in template",
            }

        if detected == expected:
            return {
                "check": "question_count",
                "status": "passed",
                "reason": f"Question count matches: {expected}",
            }

        return {
            "check": "question_count",
            "status": "warning",
            "reason": f"Question count mismatch: expected={expected}, detected={detected}",
        }

    def _check_student_exists(self, layout_data: dict, context: dict) -> dict:
        """Check if the extracted student ID exists in the database."""
        student_id = layout_data.get("student_id_from_barcode", "")
        if not student_id:
            return {
                "check": "student_exists",
                "status": "skipped",
                "reason": "No student ID extracted from barcode",
            }

        # Lazy import to avoid circular dependencies
        try:
            from apps.academics.models import Student
            exists = Student.objects.filter(student_number=student_id).exists()
            if exists:
                return {
                    "check": "student_exists",
                    "status": "passed",
                    "reason": f"Student {student_id} found",
                }
            return {
                "check": "student_exists",
                "status": "failed",
                "reason": f"Student {student_id} not found in database",
            }
        except Exception as e:
            return {
                "check": "student_exists",
                "status": "error",
                "reason": f"DB lookup error: {str(e)}",
            }

    def _check_duplicate(self, layout_data: dict, context: dict) -> dict:
        """Check for duplicate submissions."""
        student_id = layout_data.get("student_id_from_barcode", "")
        exam_id = (context or {}).get("exam_id", "")

        if not student_id or not exam_id:
            return {
                "check": "duplicate_check",
                "status": "skipped",
                "reason": "Insufficient data for duplicate check",
            }

        try:
            from apps.submissions.models import Submission
            dup_count = Submission.objects.filter(
                student__student_number=student_id,
                exam_id=exam_id,
                status__in=["completed", "needs_review", "reviewed"]
            ).count()

            if dup_count == 0:
                return {
                    "check": "duplicate_check",
                    "status": "passed",
                    "reason": "No duplicate submissions found",
                }
            return {
                "check": "duplicate_check",
                "status": "warning",
                "reason": f"Found {dup_count} existing submission(s) for this student+exam",
            }
        except Exception as e:
            return {
                "check": "duplicate_check",
                "status": "error",
                "reason": f"Duplicate check error: {str(e)}",
            }
