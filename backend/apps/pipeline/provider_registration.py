"""
Engine Provider Registration — connects all engine implementations
to the global Provider Registry at Django startup.

This runs when Django starts, registering all available providers
so the Pipeline Orchestrator can instantiate them by name.

Architecture layers covered:
  Layer 1 (Ingestion):    restoration
  Layer 2 (Understanding): alignment, layout, text_detection
  Layer 3 (Recognition):  omr, htr, modality_router, text_normalization
  Layer 4 (Verification): verification, hallucination_detection
  Layer 5 (Evaluation):   rubric, judge, confidence
  Layer 6 (Governance):   audit, grading
"""

from core.providers import registry


def register_all_providers():
    """Register all engine providers with the global registry."""

    # ==================================================================
    # LAYER 1: INGESTION
    # ==================================================================

    # ---- Document Restoration ----
    from apps.restoration.providers.image_restoration import DocumentRestorationEngine
    registry.register("restoration", "opencv", DocumentRestorationEngine)

    # ==================================================================
    # LAYER 2: UNDERSTANDING
    # ==================================================================

    # ---- Alignment ----
    from apps.alignment.providers.opencv_alignment import OpenCVAlignmentEngine
    registry.register("alignment", "opencv", OpenCVAlignmentEngine)

    # ---- Layout ----
    from apps.layout.providers.opencv_layout import OpenCVLayoutEngine
    registry.register("layout", "opencv", OpenCVLayoutEngine)

    # ---- Text Detection (Hybrid: DBNet + CRAFT — Deep Learning) ----
    from apps.detection.providers.craft_detector import CRAFTDetectorEngine

    # DBNet (PaddleOCR) — disabled due to OpenMP conflict with Qwen-VL (PyTorch)
    registry.register("text_detection", "dbnet", CRAFTDetectorEngine,
                       default_kwargs={"backend": "craft"})

    # CRAFT (VGG16) — alternative, good for English/printed
    registry.register("text_detection", "craft", CRAFTDetectorEngine,
                       default_kwargs={"backend": "craft"})

    # ---- Dynamic ROI Expansion ----
    from apps.detection.providers.dynamic_roi import DynamicROIEngine
    registry.register("dynamic_roi", "ink_tracking", DynamicROIEngine)

    # ==================================================================
    # LAYER 3: RECOGNITION
    # ==================================================================

    # ---- OMR ----
    from apps.omr.providers.opencv_omr import OpenCVOMREngine
    registry.register("omr", "opencv", OpenCVOMREngine)

    # ---- Content Classifier (Smart Blank/Handwriting Detection) ----
    from apps.recognition.providers.content_classifier import ContentClassifierEngine
    registry.register("content_classifier", "opencv", ContentClassifierEngine)

    # ---- HTR ----
    from apps.htr.providers.qwen_vl_engine import QwenVLEngine
    registry.register("htr", "qwen_vl", QwenVLEngine)

    from apps.htr.providers.paddle_engine import PaddleHTREngine
    registry.register("htr", "paddle", PaddleHTREngine)

    from apps.htr.providers.trocr_engine import TrOCREngine
    registry.register("htr", "trocr", TrOCREngine)

    from apps.htr.providers.qwen_vl_engine import QwenVLEngine
    registry.register("htr", "qwen_vl", QwenVLEngine)

    # ---- Modality Router ----
    from apps.recognition.providers.modality_router import ModalityRouterEngine
    registry.register("modality_router", "opencv", ModalityRouterEngine)

    # ---- Text Normalization ----
    from apps.recognition.providers.text_normalization import TextNormalizationEngine
    registry.register("text_normalization", "rules", TextNormalizationEngine)

    # ==================================================================
    # LAYER 4: VERIFICATION
    # ==================================================================

    # ---- Data Verification ----
    from apps.verification.providers.data_verification import DataVerificationEngine
    registry.register("verification", "data", DataVerificationEngine)

    # ---- Hallucination Detection ----
    from apps.verification.providers.hallucination_detector import HallucinationDetectorEngine
    registry.register("hallucination_detection", "rules", HallucinationDetectorEngine)

    # ==================================================================
    # LAYER 5: EVALUATION
    # ==================================================================

    # ---- Rubric ----
    from apps.rubric.providers.rubric_engine import RubricEngine
    registry.register("rubric", "default", RubricEngine)

    # ---- LLM Judge ----
    from apps.judge.providers.llm_judge import LocalLLMJudge
    registry.register("judge", "local_llm", LocalLLMJudge)

    # ---- Confidence ----
    from apps.confidence.providers.weighted_confidence import WeightedConfidenceEngine
    registry.register("confidence", "weighted", WeightedConfidenceEngine)

    # ==================================================================
    # LAYER 6: GOVERNANCE
    # ==================================================================

    # ---- Audit ----
    from apps.audit.providers.audit_engine import AuditEngine
    registry.register("audit", "default", AuditEngine)

    # ---- Final Grade ----
    from apps.grading.providers.final_grade import FinalGradeEngine
    registry.register("grading", "default", FinalGradeEngine)

    # ---- Review — handled via ReviewTask model, no provider needed ----

    # ==================================================================
    # FUTURE PROVIDERS (not yet implemented)
    # ==================================================================
    # registry.register("layout", "dbnet", DBNetLayoutEngine)        # Invizo-OCR
    # registry.register("omr", "yolo", YOLOOMREngine)                # YOLO detection
    # registry.register("htr", "hatformer", HATFormerEngine)         # Historic Arabic
    # registry.register("judge", "api", APIJudgeEngine)              # Cloud LLM
    # registry.register("htr", "glm_ocr", GLMOCREngine)             # GLM-OCR-V2
