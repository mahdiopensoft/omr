"""
Pipeline Orchestrator v2 — الموزّع المركزي بعد التفكيك الهيكلي.

التغييرات من v1:
  ❌ HTR لم يعد يقص بنفسه
  ❌ لا يوجد God Class
  ✅ الـ Orchestrator هو من يقص ويوزّع
  ✅ Dynamic ROI + Content Classifier مدمجان
  ✅ كل مرحلة مسؤولة عن شيء واحد (SRP)

Pipeline Flow:
  ┌─────────────────────────────────────────────────┐
  │  PHASE 1: IMAGE PREPARATION                     │
  │  restoration → alignment                        │
  │  (صورة خام → صورة مستقيمة نظيفة)               │
  ├─────────────────────────────────────────────────┤
  │  PHASE 2: STRUCTURE UNDERSTANDING               │
  │  layout → dynamic_roi → text_detection          │
  │  (فهم بنية الورقة + توسيع المربعات)             │
  ├─────────────────────────────────────────────────┤
  │  PHASE 3: REGION EXTRACTION & CLASSIFICATION    │
  │  RegionExtractor → content_classifier           │
  │  → modality_router                              │
  │  (قص + تصنيف فارغ/مكتوب + نوع المحتوى)         │
  ├─────────────────────────────────────────────────┤
  │  PHASE 4: RECOGNITION                           │
  │  omr (MCQ) + htr (essay) → text_normalization   │
  │  (استخراج النص والإجابات)                       │
  ├─────────────────────────────────────────────────┤
  │  PHASE 5: VERIFICATION & EVALUATION             │
  │  verification → hallucination → rubric          │
  │  → judge → confidence → audit → grade           │
  │  (تحقق + تقييم + درجة نهائية)                   │
  └─────────────────────────────────────────────────┘
"""

import logging
import os
import time
from typing import Optional

import cv2
import numpy as np

from django.utils import timezone

from core.base_engine import EngineResult
from core.providers import get_engine
from apps.pipeline.region_extractor import RegionExtractor

logger = logging.getLogger("apps.pipeline")


class PipelineOrchestrator:
    """
    الموزّع المركزي — يدير تدفق البيانات بين كل المحركات.

    المبدأ: كل محرك يستقبل بيانات جاهزة ويرجع نتيجة.
    الـ Orchestrator هو من يحضّر البيانات ويربط النتائج.
    """

    # ---- المراحل التسلسلية (Engines) ----
    # Phase 1: Image Preparation
    PHASE_1_ENGINES = ["restoration", "alignment"]

    # Phase 2: Structure Understanding
    PHASE_2_ENGINES = ["layout", "text_detection"]

    # Phase 4: Recognition (after extraction in Phase 3)
    PHASE_4_ENGINES = ["text_normalization"]

    # Phase 5: Verification & Evaluation
    PHASE_5_ENGINES = [
        "verification",
        "hallucination_detection",
        "rubric",
        "judge",
        "confidence",
    ]

    # Critical engines — pipeline stops if they fail
    CRITICAL_ENGINES = {"restoration", "alignment", "layout"}

    def __init__(self, provider_overrides: Optional[dict] = None):
        self.provider_overrides = provider_overrides or {}

    # ==================================================================
    # MAIN ENTRY POINT
    # ==================================================================

    def run(self, submission) -> dict:
        """Execute the full pipeline for a single submission."""
        start_time = time.perf_counter()
        results = {}
        context = self._build_context(submission)

        logger.info(
            "Pipeline START | submission=%s | exam=%s",
            submission.id, submission.exam_id,
        )

        submission.status = "processing"
        submission.processing_started_at = timezone.now()
        submission.save(update_fields=["status", "processing_started_at", "updated_at"])

        try:
            # ============================================================
            # PHASE 1: IMAGE PREPARATION
            # ============================================================
            phase_ok = self._run_phase(
                "Phase1_ImagePrep", self.PHASE_1_ENGINES,
                submission, results, context,
            )
            if not phase_ok:
                submission.status = "failed"
                submission.save()
                return self._finalize(submission, results, start_time)

            # Load aligned image into memory (used by all subsequent phases)
            aligned_image = self._load_aligned_image(submission, results)
            if aligned_image is None:
                submission.status = "failed"
                submission.error_message = "Failed to load aligned image"
                submission.save()
                return self._finalize(submission, results, start_time)

            # ============================================================
            # PHASE 2: STRUCTURE UNDERSTANDING
            # ============================================================
            self._run_phase(
                "Phase2_Structure", self.PHASE_2_ENGINES,
                submission, results, context,
            )

            # ============================================================
            # PHASE 3: REGION EXTRACTION & CLASSIFICATION
            # (هذه المرحلة يديرها الـ Orchestrator مباشرة — ليست engine)
            # ============================================================
            template = (context or {}).get("template", {})
            scan_dpi = template.get("expected_scan_dpi", 300)

            # 3a. Get regions from layout + apply Dynamic ROI expansion
            essay_regions = self._get_essay_regions(template, results)
            essay_regions = self._apply_dynamic_roi(
                aligned_image, essay_regions, results,
            )

            # 3b. Crop regions from aligned image
            cropped_regions = RegionExtractor.extract_regions(
                aligned_image, essay_regions, dpi=scan_dpi,
            )

            # 3c. Classify regions (blank/sparse/normal/dense)
            classified = self._classify_regions(cropped_regions, results)

            # 3d. Route modality (arabic/english/math)
            routed = self._route_modality(classified, results)

            # ============================================================
            # PHASE 4: RECOGNITION
            # ============================================================

            # 4a. OMR (MCQ)
            self._run_engine(
                "omr", submission, results, context,
                custom_input={
                    "layout_result": results.get("layout", {}).get("data", {}),
                    "image_path": self._get_aligned_path(submission, results),
                },
            )

            # 4b. HTR (Essay) — receives pre-cropped, pre-classified numpy arrays
            htr_regions = self._prepare_htr_input(routed)
            if htr_regions:
                self._run_engine(
                    "htr", submission, results, context,
                    custom_input={"regions": htr_regions},
                )
            else:
                results["htr"] = EngineResult(
                    engine_name="htr",
                    status="skipped",
                    confidence=1.0,
                    data={"message": "No regions need HTR (all blank)"},
                ).to_dict()

            # 4c. Text Normalization
            self._run_phase(
                "Phase4_Normalization", self.PHASE_4_ENGINES,
                submission, results, context,
            )

            # ============================================================
            # PHASE 5: VERIFICATION & EVALUATION
            # ============================================================
            self._run_phase(
                "Phase5_Evaluation", self.PHASE_5_ENGINES,
                submission, results, context,
            )

            # Final grading
            self._run_grading(submission, results, context)

            # Determine review requirement
            conf_data = results.get("confidence", {}).get("data", {})
            decision = conf_data.get("decision", "full_review")
            if decision in ("quick_review", "full_review"):
                submission.status = "needs_review"
            elif submission.status != "failed":
                submission.status = "completed"

            # Audit
            self._run_audit(submission, results, context, start_time)

        except Exception as exc:
            logger.error(
                "Pipeline CRASHED | submission=%s | error=%s",
                submission.id, str(exc), exc_info=True,
            )
            submission.status = "failed"
            submission.error_message = str(exc)

        return self._finalize(submission, results, start_time)

    # ==================================================================
    # PHASE RUNNERS
    # ==================================================================

    def _run_phase(
        self, phase_name: str, engines: list,
        submission, results: dict, context: dict,
    ) -> bool:
        """Run a sequence of engines. Returns False if critical engine fails."""
        for engine_name in engines:
            success = self._run_engine(
                engine_name, submission, results, context,
            )
            if not success and engine_name in self.CRITICAL_ENGINES:
                logger.error(
                    "%s: critical engine '%s' failed, aborting",
                    phase_name, engine_name,
                )
                submission.error_message = (
                    f"Critical engine '{engine_name}' failed: "
                    f"{results.get(engine_name, {}).get('errors', [])}"
                )
                return False
        return True

    def _run_engine(
        self, engine_name: str, submission, results: dict,
        context: dict, custom_input: dict = None,
    ) -> bool:
        """Run a single engine. Returns True if successful."""
        provider_name = self.provider_overrides.get(engine_name)

        try:
            engine = get_engine(engine_name, provider_name)
        except KeyError:
            logger.warning("Engine '%s' not registered, skipping", engine_name)
            results[engine_name] = EngineResult(
                engine_name=engine_name, status="skipped",
            ).to_dict()
            return True  # Not a failure, just skipped

        engine_input = custom_input or self._prepare_input(
            engine_name, submission, results,
        )

        result = engine.process(engine_input, context)
        results[engine_name] = result.to_dict()
        self._store_result(submission, engine_name, result)

        return result.is_success

    # ==================================================================
    # PHASE 3: REGION PROCESSING (Orchestrator-managed)
    # ==================================================================

    def _get_essay_regions(self, template: dict, results: dict) -> list:
        """Get essay regions from template."""
        regions = template.get("essay_regions", [])
        if not regions:
            logger.info("No essay regions in template. Bypassing for arbitrary paper testing (using full image).")
            regions = [{"question_id": 999, "region": {"x": 0, "y": 0, "w": 9999, "h": 9999}}]
        logger.info("Essay regions from template: %d", len(regions))
        return regions

    def _apply_dynamic_roi(
        self, image: np.ndarray, regions: list, results: dict,
    ) -> list:
        """Apply Dynamic ROI expansion to essay regions."""
        if not regions:
            return regions

        try:
            roi_engine = get_engine("dynamic_roi")
            roi_input = {
                "image": image,
                "regions": [
                    {
                        "question_id": r.get("question_id", i),
                        "x": r.get("region", r).get("x", 0),
                        "y": r.get("region", r).get("y", 0),
                        "w": r.get("region", r).get("width", r.get("region", r).get("w", 0)),
                        "h": r.get("region", r).get("height", r.get("region", r).get("h", 0)),
                    }
                    for i, r in enumerate(regions)
                ],
            }
            roi_result = roi_engine.process(roi_input)
            results["dynamic_roi"] = roi_result.to_dict()

            if roi_result.is_success:
                expanded = roi_result.data.get("regions", [])
                updated = []
                for orig, exp in zip(regions, expanded):
                    eb = exp.get("expanded_bbox", exp.get("original_bbox"))
                    updated.append({
                        "question_id": orig.get("question_id", 0),
                        "region": {
                            "x": eb[0], "y": eb[1],
                            "width": eb[2], "height": eb[3],
                        },
                    })
                logger.info(
                    "Dynamic ROI: %d/%d regions expanded",
                    exp.get("was_expanded", False) and 1 or 0,
                    len(regions),
                )
                return updated

        except KeyError:
            logger.info("Dynamic ROI engine not registered, using original regions")
        except Exception as e:
            logger.warning("Dynamic ROI failed: %s, using original regions", e)

        return regions

    def _classify_regions(
        self, cropped_regions: list, results: dict,
    ) -> list:
        """Classify regions as blank/sparse/normal/dense."""
        valid_regions = [
            r for r in cropped_regions if r.get("image") is not None
        ]
        if not valid_regions:
            return cropped_regions

        try:
            classifier = get_engine("content_classifier")
            cls_input = {
                "regions": [
                    {
                        "question_id": r["question_id"],
                        "image": r["image"],
                    }
                    for r in valid_regions
                ],
            }
            cls_result = classifier.process(cls_input)
            results["content_classifier"] = cls_result.to_dict()

            if cls_result.is_success:
                classifications = {
                    c["question_id"]: c
                    for c in cls_result.data.get("classifications", [])
                }
                for region in cropped_regions:
                    q_id = region["question_id"]
                    cls = classifications.get(q_id, {})
                    region["density"] = cls.get("density", "unknown")
                    region["should_send_to_htr"] = cls.get("should_send_to_htr", True)

                logger.info(
                    "ContentClassifier: %d blank, %d to HTR",
                    cls_result.data.get("blank_count", 0),
                    cls_result.data.get("htr_required", len(valid_regions)),
                )

        except KeyError:
            logger.info("ContentClassifier not registered, sending all to HTR")
            for r in cropped_regions:
                r["should_send_to_htr"] = True
        except Exception as e:
            logger.warning("ContentClassifier failed: %s", e)
            for r in cropped_regions:
                r["should_send_to_htr"] = True

        return cropped_regions

    def _route_modality(self, classified: list, results: dict) -> list:
        """Route each region to correct model/prompt."""
        to_route = [
            r for r in classified
            if r.get("image") is not None and r.get("should_send_to_htr", True)
        ]
        if not to_route:
            return classified

        try:
            router = get_engine("modality_router")
            router_input = {
                "regions": [
                    {"question_id": r["question_id"], "image": r["image"]}
                    for r in to_route
                ],
            }
            router_result = router.process(router_input)
            results["modality_router"] = router_result.to_dict()

            if router_result.is_success:
                decisions = {
                    d["question_id"]: d["decision"]
                    for d in router_result.data.get("decisions", [])
                }
                for region in classified:
                    q_id = region["question_id"]
                    decision = decisions.get(q_id, {})
                    region["language"] = self._decision_to_language(decision)

        except (KeyError, Exception) as e:
            logger.info("ModalityRouter skipped: %s", e)
            for r in classified:
                r.setdefault("language", "auto")

        return classified

    def _decision_to_language(self, decision: dict) -> str:
        """Convert modality decision to language hint."""
        ptype = decision.get("primary_type", "")
        if ptype == "arabic_text":
            return "arabic"
        elif ptype == "english_text":
            return "english"
        return "auto"

    def _prepare_htr_input(self, routed: list) -> list:
        """Filter and format regions for HTR engine."""
        htr_regions = []
        for r in routed:
            if r.get("image") is None:
                continue
            if not r.get("should_send_to_htr", True):
                continue
            htr_regions.append({
                "question_id": r["question_id"],
                "image": r["image"],
                "language": r.get("language", "auto"),
            })
        return htr_regions

    # ==================================================================
    # INPUT PREPARATION (for sequential engines)
    # ==================================================================

    def _prepare_input(self, engine_name: str, submission, results: dict):
        """Prepare input for sequential engines."""
        if engine_name == "restoration":
            return {"image_path": submission.original_image.path}

        elif engine_name == "alignment":
            restored = results.get("restoration", {}).get("data", {})
            return {
                "image_path": restored.get(
                    "restored_image_path",
                    submission.original_image.path,
                ),
            }

        elif engine_name == "layout":
            return {
                "image_path": self._get_aligned_path(submission, results),
                "alignment_result": results.get("alignment", {}).get("data", {}),
            }

        elif engine_name == "text_detection":
            return {
                "image_path": self._get_aligned_path(submission, results),
            }

        elif engine_name == "text_normalization":
            htr_data = results.get("htr", {}).get("data", {})
            return {
                "questions": htr_data.get("questions", []),
                "level": "standard",
            }

        elif engine_name == "hallucination_detection":
            htr_data = results.get("htr", {}).get("data", {})
            return {
                "questions": htr_data.get("questions", []),
                "expected_language": "arabic",
            }

        elif engine_name == "verification":
            return {
                "layout_result": results.get("layout", {}).get("data", {}),
                "omr_result": results.get("omr", {}).get("data", {}),
            }

        elif engine_name == "judge":
            return {"htr_result": results.get("htr", {}).get("data", {})}

        elif engine_name == "confidence":
            return {
                "alignment_confidence": results.get("alignment", {}).get("confidence", 0),
                "omr_confidence": results.get("omr", {}).get("confidence", 0),
                "htr_confidence": results.get("htr", {}).get("confidence", 0),
                "judge_confidence": results.get("judge", {}).get("confidence", 0),
                "omr_data": results.get("omr", {}).get("data", {}),
                "layout_data": results.get("layout", {}).get("data", {}),
            }

        elif engine_name == "rubric":
            return {
                "htr_result": results.get("htr", {}).get("data", {}),
            }

        return {}

    # ==================================================================
    # HELPERS
    # ==================================================================

    def _get_aligned_path(self, submission, results: dict) -> str:
        """Get aligned image path (fallback to original)."""
        return (
            results.get("alignment", {}).get("data", {})
            .get("transformed_image_path", submission.original_image.path)
        )

    def _load_aligned_image(
        self, submission, results: dict
    ) -> Optional[np.ndarray]:
        """Load aligned image into numpy array."""
        path = self._get_aligned_path(submission, results)
        if not os.path.exists(path):
            logger.error("Aligned image not found: %s", path)
            return None
        image = cv2.imread(path)
        if image is None:
            logger.error("Failed to read aligned image: %s", path)
        return image

    def _build_context(self, submission) -> dict:
        """Build shared context."""
        context = {
            "submission_id": str(submission.id),
            "exam_id": str(submission.exam_id),
        }
        if submission.exam and submission.exam.template:
            context["template"] = submission.exam.template.template_data
        if hasattr(submission.exam, "answer_key"):
            context["answer_key"] = {
                "mcq_answers": submission.exam.answer_key.mcq_answers,
                "mcq_marks_per_question": float(
                    submission.exam.answer_key.mcq_marks_per_question
                ),
                "essay_rubrics": submission.exam.answer_key.essay_rubrics,
            }
        return context

    def _store_result(self, submission, engine_name: str, result: EngineResult):
        """Store engine result on submission model."""
        field_map = {
            "alignment": "alignment_result",
            "layout": "layout_result",
            "omr": "omr_result",
            "htr": "htr_result",
            "verification": "verification_result",
            "judge": "judge_result",
            "confidence": "confidence_result",
        }
        field = field_map.get(engine_name)
        if field:
            setattr(submission, field, result.to_dict())
            submission.current_engine = engine_name
            submission.save(update_fields=[field, "current_engine", "updated_at"])

    def _run_grading(self, submission, results: dict, context: dict):
        """Calculate final grade."""
        try:
            grading_input = {
                "omr_result": results.get("omr", {}),
                "judge_result": results.get("judge", {}),
                "confidence_result": results.get("confidence", {}),
            }
            grading_engine = get_engine("grading")
            grading_result = grading_engine.process(grading_input, context)
            results["grading"] = grading_result.to_dict()

            submission.mcq_score = grading_result.data.get("mcq_score", 0.0)
            submission.essay_score = grading_result.data.get("essay_score", 0.0)
            submission.total_score = grading_result.data.get("total_score", 0.0)
            submission.overall_confidence = grading_result.confidence
            submission.save(update_fields=[
                "mcq_score", "essay_score", "total_score",
                "overall_confidence", "updated_at",
            ])
        except Exception as e:
            logger.error("Grading failed: %s", e, exc_info=True)
            self._fallback_grade(submission, results)

    def _fallback_grade(self, submission, results: dict):
        """Fallback grading if engine fails."""
        omr_data = results.get("omr", {}).get("data", {})
        judge_data = results.get("judge", {}).get("data", {})
        mcq = omr_data.get("total_score", 0.0)
        essay = sum(q.get("score", 0) for q in judge_data.get("questions", []))
        submission.mcq_score = mcq
        submission.essay_score = essay
        submission.total_score = float(mcq) + float(essay)
        submission.save(update_fields=[
            "mcq_score", "essay_score", "total_score", "updated_at",
        ])

    def _run_audit(self, submission, results, context, start_time):
        """Execute audit engine."""
        try:
            audit_input = {
                "alignment": results.get("alignment", {}),
                "layout": results.get("layout", {}),
                "omr": results.get("omr", {}),
                "htr": results.get("htr", {}),
                "verification": results.get("verification", {}),
                "judge": results.get("judge", {}),
                "confidence": results.get("confidence", {}),
                "grading": results.get("grading", {}),
                "raw_image_url": (
                    submission.original_image.url
                    if submission.original_image else ""
                ),
                "aligned_image_url": (
                    results.get("alignment", {}).get("data", {})
                    .get("transformed_image_path", "")
                ),
                "final_grade": float(submission.total_score or 0.0),
                "total_time_ms": (time.perf_counter() - start_time) * 1000,
            }
            audit_engine = get_engine("audit")
            audit_result = audit_engine.process(audit_input, context)
            results["audit"] = audit_result.to_dict()
        except Exception as e:
            logger.error("Audit failed: %s", e, exc_info=True)

    def _finalize(self, submission, results: dict, start_time: float) -> dict:
        """Finalize pipeline execution."""
        total_time = (time.perf_counter() - start_time) * 1000
        submission.processing_completed_at = timezone.now()
        submission.processing_time_ms = total_time
        submission.save()

        logger.info(
            "Pipeline END | submission=%s | status=%s | time=%.1fms",
            submission.id, submission.status, total_time,
        )

        return {
            "submission_id": str(submission.id),
            "status": submission.status,
            "total_time_ms": total_time,
            "engine_results": results,
        }
