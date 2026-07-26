"""
Rubric Engine Provider — تفكيك معايير التصحيح وتحضيرها للـ Judge.

يأخذ الـ RubricTemplate من قاعدة البيانات ويحضرها بصيغة
قابلة للاستخدام من قبل الـ LLM Judge.
"""

import logging

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.rubric")


class RubricEngine(BaseEngine):

    @property
    def engine_name(self) -> str:
        return "rubric"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Prepare rubrics for the Judge engine.

        Args:
            context: {"exam_id": UUID, "answer_key": {...}}
        """
        answer_key = (context or {}).get("answer_key", {})
        essay_rubrics = answer_key.get("essay_rubrics", [])

        if not essay_rubrics:
            # Try loading from database
            exam_id = (context or {}).get("exam_id")
            if exam_id:
                essay_rubrics = self._load_from_db(exam_id)

        if not essay_rubrics:
            return EngineResult(
                engine_name=self.engine_name,
                status="skipped",
                confidence=1.0,
                data={"message": "No essay rubrics configured", "rubrics": []},
                provider_used="default",
            )

        # Validate and normalize rubrics
        validated_rubrics = []
        issues = []

        for i, rubric in enumerate(essay_rubrics):
            validated, rubric_issues = self._validate_rubric(rubric, i + 1)
            validated_rubrics.append(validated)
            issues.extend(rubric_issues)

        confidence = 1.0 if not issues else max(0.5, 1.0 - len(issues) * 0.1)

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=round(confidence, 4),
            data={
                "rubrics": validated_rubrics,
                "total_rubrics": len(validated_rubrics),
                "total_max_score": sum(r.get("max_score", 0) for r in validated_rubrics),
                "issues": issues,
            },
            provider_used="default",
        )

    def _validate_rubric(self, rubric: dict, question_num: int) -> tuple:
        """Validate a rubric and fill defaults."""
        issues = []

        # Ensure required fields
        validated = {
            "question_number": rubric.get("question_number", question_num),
            "question_id": rubric.get("question_id", question_num),
            "question_text": rubric.get("question_text", ""),
            "reference_answer": rubric.get("reference_answer", ""),
            "criteria": rubric.get("criteria", []),
            "max_score": 0,
        }

        if not validated["question_text"]:
            issues.append(f"Q{question_num}: missing question_text")

        if not validated["criteria"]:
            issues.append(f"Q{question_num}: missing criteria")

        # Calculate max score from criteria
        for c in validated["criteria"]:
            if "name" not in c:
                issues.append(f"Q{question_num}: criterion missing name")
            if "points" not in c:
                issues.append(f"Q{question_num}: criterion '{c.get('name', '?')}' missing points")
                c["points"] = 0
            validated["max_score"] += float(c.get("points", 0))

        return validated, issues

    def _load_from_db(self, exam_id) -> list:
        """Load rubrics from RubricTemplate model."""
        try:
            from apps.rubric.models import RubricTemplate
            templates = RubricTemplate.objects.filter(exam_id=exam_id).order_by("question_number")
            return [
                {
                    "question_number": t.question_number,
                    "question_text": t.question_text,
                    "reference_answer": t.reference_answer,
                    "criteria": t.criteria,
                    "max_score": float(t.max_score),
                }
                for t in templates
            ]
        except Exception as e:
            logger.warning("Failed to load rubrics from DB: %s", str(e))
            return []
