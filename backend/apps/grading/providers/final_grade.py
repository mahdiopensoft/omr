"""
Final Grade Engine Provider — تجميع الدرجة النهائية.

يأخذ نتائج OMR + Judge ويحسب الدرجة الإجمالية.
"""

import logging

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.grading")


class FinalGradeEngine(BaseEngine):

    @property
    def engine_name(self) -> str:
        return "grading"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Calculate the final grade.

        Args:
            input_data: {
                "omr_result": OMR engine output,
                "judge_result": LLM Judge output,
                "confidence_result": Confidence engine output
            }
        """
        omr_data = input_data.get("omr_result", {})
        judge_data = input_data.get("judge_result", {})
        confidence_data = input_data.get("confidence_result", {})

        # Extract inner dictionaries depending on serialization format
        omr_inner = omr_data.get("data", {}) if isinstance(omr_data, dict) else getattr(omr_data, "data", {})
        mcq_score = float(omr_inner.get("total_score", 0))
        mcq_max = float(omr_inner.get("max_score", 0))

        # Essay score
        judge_inner = judge_data.get("data", {}) if isinstance(judge_data, dict) else getattr(judge_data, "data", {})
        essay_questions = judge_inner.get("questions", [])
        essay_score = sum(float(q.get("score", 0)) for q in essay_questions)
        essay_max = sum(float(q.get("max_score", 0)) for q in essay_questions)

        # Total
        total_score = mcq_score + essay_score
        total_max = mcq_max + essay_max
        percentage = round((total_score / total_max * 100) if total_max > 0 else 0, 2)

        # Pass/fail from exam settings
        answer_key = (context or {}).get("answer_key", {})
        passing_percentage = 50.0  # Default

        conf_val = confidence_data.get("confidence", 0) if isinstance(confidence_data, dict) else getattr(confidence_data, "confidence", 0.0)
        conf_inner = confidence_data.get("data", {}) if isinstance(confidence_data, dict) else getattr(confidence_data, "data", {})

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=float(conf_val or 0.0),
            data={
                "mcq_score": mcq_score,
                "mcq_max": mcq_max,
                "essay_score": essay_score,
                "essay_max": essay_max,
                "total_score": total_score,
                "total_max": total_max,
                "percentage": percentage,
                "is_passing": percentage >= passing_percentage,
                "needs_review": conf_inner.get("decision") != "automatic_accept",
            },
            provider_used="default",
        )
