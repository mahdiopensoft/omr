"""
OpenCV OMR Provider — Classical bubble detection using pixel density analysis.
Upgraded to support rigorous geometric coordinates (dx_mm, dy_mm) and confidence zones (safe_region, expanded_region).

Pipeline (per the pl.md specification):
  Aligned Image (from Alignment Engine)
       ↓
  Load Template (bubble regions with coordinates)
       ↓
  For each MCQ question:
     → Crop each bubble region (A, B, C, D)
     → Convert to grayscale → threshold
     → Calculate darkness percentage (black pixels / total pixels)
     → If darkness > 60% → FILLED
     → If 40%-60% → AMBIGUOUS (needs review)
     → If < 40% → EMPTY
       ↓
  Select the darkest bubble as the answer
       ↓
  Calculate confidence score per question
       ↓
  Match against answer key → score

This is the classical approach (Pattern 1 from pl.md):
  OpenCV + Adaptive Threshold + OMR

For Pattern 3 (OpenCV + OMR + AI Verification),
the AI verification layer runs after this via the Verification Engine.
"""

import logging
import os
import cv2
import numpy as np

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.omr")

# Calibrated thresholds from measuring actual printed OMR sheets at 300 DPI:
# - Blank bubble ring (printed outline):  fill_ratio ≈ 0.20-0.25
# - Fully filled bubble:                  fill_ratio ≈ 0.60-0.85
# - Crossed / partially filled:           fill_ratio ≈ 0.30-0.55
# - Erased (smudge):                      fill_ratio ≈ 0.28-0.42
EMPTY_THRESHOLD  = 0.28   # below = only printed ring = EMPTY
FILLED_THRESHOLD = 0.55   # above = solid dark fill    = FILLED
INK_DARK_THR     = 0.25   # darkness in safe region distinguishing crossed vs erased
MM_TO_INCH       = 25.4
DEFAULT_FILLED_THRESHOLD = FILLED_THRESHOLD  # backward compat alias
DEFAULT_AMBIGUOUS_LOW    = EMPTY_THRESHOLD

class OpenCVOMREngine(BaseEngine):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Lazy-load AI verifier to avoid startup delay when not needed
        self._ai_verifier = None

    @property
    def ai_verifier(self):
        if self._ai_verifier is None:
            from apps.omr.providers.ai_verification import AIBubbleVerifier
            self._ai_verifier = AIBubbleVerifier()
        return self._ai_verifier

    @property
    def engine_name(self) -> str:
        return "omr"

    def _mm_to_px(self, mm: float, dpi: int) -> int:
        return int(mm * (dpi / MM_TO_INCH))

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        image_path = input_data.get("image_path")
        if not image_path or not os.path.exists(image_path):
            return EngineResult(engine_name=self.engine_name, status="error", errors=[f"Image not found: {image_path}"])

        template_raw = (context or {}).get("template", {})
        if hasattr(template_raw, "model_dump"):
            template = template_raw.model_dump()
        elif isinstance(template_raw, dict):
            template = template_raw
        else:
            template = {}

        answer_key = (context or {}).get("answer_key", {})
        mcq_questions = template.get("mcq_questions", [])
        scan_dpi = template.get("expected_scan_dpi", 300)

        if not mcq_questions:
            return EngineResult(engine_name=self.engine_name, status="skipped", confidence=1.0, data={"message": "No MCQ"})

        image = cv2.imread(image_path)
        if image is None:
            return EngineResult(engine_name=self.engine_name, status="error", errors=["Failed to load aligned image"])

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image.copy()
        
        # Calculate block size dynamically based on DPI to avoid hollowing out solid bubble centers
        # The block size must be significantly larger than the bubble size (which is ~53px at 300 DPI)
        block_size = int(scan_dpi / 2)
        if block_size % 2 == 0:
            block_size += 1
        block_size = max(block_size, 31)
        
        binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, block_size, 8)

        mcq_answers = answer_key.get("mcq_answers", {})
        marks_per_q = float(answer_key.get("mcq_marks_per_question", 1))

        question_results = []
        total_correct = 0
        total_answered = 0
        total_ambiguous = 0
        confidences = []

        for q in mcq_questions:
            q_id = q["question_id"]
            choices = q.get("choices", [])
            q_result = self._process_question(binary, gray, q_id, choices, mcq_answers, marks_per_q, scan_dpi)
            question_results.append(q_result)

            if q_result["is_correct"]: total_correct += 1
            if q_result["marked_choice"]: total_answered += 1
            if q_result["bubble_state"] == "ambiguous": total_ambiguous += 1
            confidences.append(q_result["final_confidence"])

        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        if total_ambiguous > 0:
            avg_confidence = max(avg_confidence - min(total_ambiguous * 0.05, 0.3), 0.0)

        total_score = total_correct * marks_per_q
        max_score = len(mcq_questions) * marks_per_q
        return EngineResult(
            engine_name=self.engine_name, 
            status="success", 
            confidence=round(avg_confidence, 4),
            data={
                "answers": {q["question_id"]: q["marked_choice"] for q in question_results},
                "ambiguous_bubbles": [q["question_id"] for q in question_results if q["bubble_state"] == "ambiguous"],
                "questions": question_results, 
                "total_questions": len(mcq_questions),
                "total_score": total_score,
                "max_score": max_score,
                "ambiguous_count": total_ambiguous,
            }, 
            provider_used="opencv"
        )

    def _process_question(self, binary_image: np.ndarray, gray_image: np.ndarray, question_id: int, choices: list, answer_key: dict, marks_per_q: float, dpi: int) -> dict:
        darkness_values   = {}
        classical_results = {}   # raw OpenCV classification per choice
        bubble_crops      = {}   # raw gray crops per choice (for AI)

        for choice_data in choices:
            choice_label = choice_data["choice"]
            safe = choice_data.get("safe_region", choice_data.get("region", {}))
            bubble = choice_data.get("bubble_region", choice_data.get("region", {}))

            # 1. First Pass: Pixel Density in Safe Region
            sx = self._mm_to_px(safe.get("dx_mm", 0), dpi)
            sy = self._mm_to_px(safe.get("dy_mm", 0), dpi)
            sw = self._mm_to_px(safe.get("width_mm", 0), dpi)
            sh = self._mm_to_px(safe.get("height_mm", 0), dpi)

            best_darkness = 0.0
            img_h, img_w = binary_image.shape[:2]

            for shift_x in range(-4, 5, 2):
                for shift_y in range(-4, 5, 2):
                    cur_x = max(0, min(sx + shift_x, img_w - sw))
                    cur_y = max(0, min(sy + shift_y, img_h - sh))
                    safe_roi = binary_image[cur_y:cur_y+sh, cur_x:cur_x+sw]
                    if safe_roi.size > 0:
                        cur_darkness = cv2.countNonZero(safe_roi) / safe_roi.size
                        if cur_darkness > best_darkness:
                            best_darkness = cur_darkness

            darkness = best_darkness
            darkness_values[choice_label] = round(darkness, 4)

            # 2. Otsu fill-ratio on the full bubble bounding box
            if darkness > 0.06:  # skip pure white pixels
                bx = self._mm_to_px(bubble.get("dx_mm", 0), dpi)
                by = self._mm_to_px(bubble.get("dy_mm", 0), dpi)
                bw = self._mm_to_px(bubble.get("width_mm", 0), dpi)
                bh = self._mm_to_px(bubble.get("height_mm", 0), dpi)
                bubble_gray_roi = gray_image[by:by+bh, bx:bx+bw]

                if bubble_gray_roi.size > 0:
                    _, bubble_otsu = cv2.threshold(
                        bubble_gray_roi, 0, 255,
                        cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
                    fill_ratio = cv2.countNonZero(bubble_otsu) / bubble_otsu.size

                    if fill_ratio > FILLED_THRESHOLD:
                        classical_results[choice_label] = "filled"
                        bubble_crops[choice_label]      = bubble_gray_roi
                    elif fill_ratio < EMPTY_THRESHOLD:
                        classical_results[choice_label] = "empty"
                        bubble_crops[choice_label]      = bubble_gray_roi
                    else:
                        # Ambiguous zone — use safe-region darkness to distinguish
                        if darkness > INK_DARK_THR:
                            classical_results[choice_label] = "crossed"
                        else:
                            classical_results[choice_label] = "erased"
                        bubble_crops[choice_label] = bubble_gray_roi
                else:
                    classical_results[choice_label] = "empty"
            else:
                classical_results[choice_label] = "empty"

        # ── Pass 2: AI verification on all collected crops ──────────────────
        ai_results   = dict(classical_results)  # start from classical
        ai_conf_data = {}  # store confidence per choice

        if bubble_crops:
            crop_keys  = list(bubble_crops.keys())
            crop_imgs  = [bubble_crops[k] for k in crop_keys]
            predictions = self.ai_verifier.predict_batch(crop_imgs)

            for key, pred in zip(crop_keys, predictions):
                ai_results[key]   = pred["label"]
                ai_conf_data[key] = pred
                classical_lbl     = classical_results[key]
                if pred["label"] != classical_lbl:
                    logger.debug(
                        f"  [AI] Q{question_id} {key}: "
                        f"{classical_lbl} → {pred['label']} "
                        f"({pred['confidence']:.0%})"
                    )

        # ── Classify question state from AI results ─────────────────────────
        filled_choices  = [lbl for lbl, st in ai_results.items() if st == "filled"]
        crossed_choices = [lbl for lbl, st in ai_results.items() if st == "crossed"]
        erased_choices  = [lbl for lbl, st in ai_results.items() if st == "erased"]
        half_choices    = [lbl for lbl, st in ai_results.items() if st == "half_filled"]

        # Compute question-level confidence from AI data
        question_confidence = 1.0
        for key, pred in ai_conf_data.items():
            if pred.get("needs_review", False):
                question_confidence = min(question_confidence, pred["confidence"])


        if len(filled_choices) == 1:
            marked_choice   = filled_choices[0]
            bubble_state    = "filled"
            final_confidence = question_confidence
            if crossed_choices or half_choices:
                final_confidence = min(final_confidence, 0.85)
        elif len(filled_choices) > 1:
            marked_choice   = None
            bubble_state    = "ambiguous"
            final_confidence = 0.20
        else:
            marked_choice = None
            if crossed_choices:
                bubble_state    = "crossed"
                final_confidence = question_confidence
            elif erased_choices:
                bubble_state    = "erased"
                final_confidence = question_confidence
            elif half_choices:
                bubble_state    = "half_filled"
                final_confidence = min(question_confidence, 0.60)
            else:
                bubble_state    = "empty"
                final_confidence = 1.0

        correct_choice = answer_key.get(str(question_id))
        is_correct = (marked_choice == correct_choice) if marked_choice and correct_choice else None

        return {
            "question_id":       question_id,
            "marked_choice":     marked_choice,
            "correct_choice":    correct_choice,
            "is_correct":        is_correct,
            "bubble_state":      bubble_state,
            "choice_confidences": darkness_values,
            "ai_results":        ai_results,
            "ai_confidence":     ai_conf_data,     # per-choice confidence data
            "final_confidence":  round(final_confidence, 4),
            "marks_awarded":     marks_per_q if is_correct else 0,
        }
