"""
Audit Engine Provider — تسجيل كل العمليات في audit_log.

يسجل:
- كل مرحلة في الـ Pipeline
- كل تغيير في الدرجات
- كل مراجعة بشرية
- كل خطأ في المعالجة
"""

import logging
import json

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.audit")


class AuditEngine(BaseEngine):

    @property
    def engine_name(self) -> str:
        return "audit"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Create audit log entry for a completed pipeline run.

        Args:
            input_data: All engine results combined
            context: Submission + exam metadata
        """
        submission_id = (context or {}).get("submission_id")

        # Collect engine trace
        engines_trace = {}
        for key in [
            "alignment_result", "layout_result", "omr_result",
            "htr_result", "verification_result", "rubric_result",
            "judge_result", "confidence_result", "grading_result"
        ]:
            result = input_data.get(key)
            if result:
                engines_trace[key] = {
                    "status": result.get("status", "unknown"),
                    "confidence": result.get("confidence", 0),
                    "provider": result.get("provider_used", ""),
                    "processing_time_ms": result.get("processing_time_ms", 0),
                    "errors": result.get("errors", []),
                }

        # Save to database
        if submission_id:
            try:
                from apps.audit.models import AuditLog
                AuditLog.objects.create(
                    submission_id=submission_id,
                    reviewer_id=None,
                    raw_image_url=input_data.get("raw_image_url", ""),
                    aligned_image_url=input_data.get("aligned_image_url", ""),
                    alignment_payload=input_data.get("alignment", {}),
                    layout_payload=input_data.get("layout", {}),
                    omr_payload=input_data.get("omr", {}),
                    htr_payload=input_data.get("htr", {}),
                    verification_payload=input_data.get("verification", {}),
                    judge_payload=input_data.get("judge", {}),
                    confidence_payload=input_data.get("confidence", {}),
                    final_grade=input_data.get("final_grade"),
                    confidence_score=float(input_data.get("confidence", {}).get("confidence", 0.0)),
                    decision_rule=input_data.get("confidence", {}).get("data", {}).get("decision", ""),
                    total_processing_time_ms=float(input_data.get("total_time_ms", 0.0)),
                )
                logger.info("Audit log created for submission %s", submission_id)
            except Exception as e:
                logger.error("Failed to create audit log: %s", str(e), exc_info=True)

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=1.0,
            data={
                "engines_traced": list(engines_trace.keys()),
                "total_engines_ran": len(engines_trace),
                "all_passed": all(
                    t.get("status") in ("success", "skipped")
                    for t in engines_trace.values()
                ),
            },
            provider_used="default",
        )
