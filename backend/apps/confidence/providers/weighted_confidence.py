"""
Confidence Engine Provider — حساب الثقة الإجمالية واتخاذ القرار.

الصيغة (من pl.md):
  overall = W_align × alignment + W_omr × omr + W_htr × htr + W_judge × judge

  الأوزان الافتراضية:
    Alignment = 0.05 (5%)
    OMR       = 0.20 (20%)
    HTR       = 0.40 (40%)
    Judge     = 0.35 (35%)

  القرار:
    ≥ 0.95  → automatic_accept  (لا مراجعة — النظام واثق تماماً)
    0.80-0.94 → quick_review    (مراجعة سريعة — نظرة خاطفة)
    0.50-0.79 → full_review     (مراجعة كاملة — يجب التحقق)
    < 0.50  → reject            (رفض — الثقة منخفضة جداً)

  Flags (أعلام التحذير):
    - low_alignment: alignment < 0.70
    - ambiguous_omr:  أي سؤال OMR بحالة "ambiguous"
    - low_htr:        htr < 0.60
    - low_judge:      judge < 0.50
    - no_barcode:     لم يتم قراءة الباركود
"""

import logging

from django.conf import settings

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.confidence")


class WeightedConfidenceEngine(BaseEngine):
    """
    Calculates overall confidence using weighted average from all engines
    and determines the review decision.
    """

    @property
    def engine_name(self) -> str:
        return "confidence"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Calculate weighted confidence score.

        Args:
            input_data: {
                "alignment_confidence": 0.97,
                "omr_confidence": 0.89,
                "htr_confidence": 0.75,
                "judge_confidence": 0.82
            }
        """
        engine_config = getattr(settings, "ENGINE_CONFIG", {})

        # Extract individual confidence scores
        alignment_conf = float(input_data.get("alignment_confidence", 0))
        omr_conf = float(input_data.get("omr_confidence", 0))
        htr_conf = float(input_data.get("htr_confidence", 0))
        judge_conf = float(input_data.get("judge_confidence", 0))

        # Get weights
        w_align = engine_config.get("CONFIDENCE_WEIGHT_ALIGNMENT", 0.05)
        w_omr = engine_config.get("CONFIDENCE_WEIGHT_OMR", 0.20)
        w_htr = engine_config.get("CONFIDENCE_WEIGHT_HTR", 0.40)
        w_judge = engine_config.get("CONFIDENCE_WEIGHT_JUDGE", 0.35)

        # Adaptive weighting: if HTR or Judge didn't run (essay-less exam),
        # redistribute weights to OMR
        has_essays = htr_conf > 0 or judge_conf > 0

        if not has_essays:
            # MCQ-only exam → OMR gets 90%, alignment gets 10%
            w_align = 0.10
            w_omr = 0.90
            w_htr = 0.0
            w_judge = 0.0
            logger.info("MCQ-only exam detected — using OMR-heavy weights")

        weights_used = {
            "alignment": w_align,
            "omr": w_omr,
            "htr": w_htr,
            "judge": w_judge,
        }

        # Calculate weighted confidence
        overall = (
            w_align * alignment_conf
            + w_omr * omr_conf
            + w_htr * htr_conf
            + w_judge * judge_conf
        )
        overall = round(min(max(overall, 0.0), 1.0), 4)

        # Generate flags
        flags = self._generate_flags(
            alignment_conf, omr_conf, htr_conf, judge_conf,
            input_data, context
        )

        # Apply flag penalty
        if flags:
            penalty = min(len(flags) * 0.03, 0.15)
            overall = round(max(overall - penalty, 0.0), 4)

        # Determine decision
        threshold_accept = engine_config.get("CONFIDENCE_AUTO_ACCEPT", 0.95)
        threshold_quick = engine_config.get("CONFIDENCE_QUICK_REVIEW", 0.80)
        threshold_full = engine_config.get("CONFIDENCE_FULL_REVIEW", 0.50)

        if overall >= threshold_accept and not flags:
            decision = "automatic_accept"
        elif overall >= threshold_quick:
            decision = "quick_review"
        elif overall >= threshold_full:
            decision = "full_review"
        else:
            decision = "reject"

        logger.info(
            "Confidence: %.4f → %s | align=%.2f omr=%.2f htr=%.2f judge=%.2f | flags=%s",
            overall, decision, alignment_conf, omr_conf, htr_conf, judge_conf, flags
        )

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=overall,
            data={
                "overall_confidence": overall,
                "decision": decision,
                "breakdown": {
                    "alignment": alignment_conf,
                    "omr": omr_conf,
                    "htr": htr_conf,
                    "judge": judge_conf,
                },
                "weights_used": weights_used,
                "flags": flags,
                "thresholds": {
                    "auto_accept": threshold_accept,
                    "quick_review": threshold_quick,
                    "full_review": threshold_full,
                },
            },
            provider_used="weighted",
        )

    def _generate_flags(
        self, alignment_conf, omr_conf, htr_conf, judge_conf,
        input_data, context
    ) -> list:
        """Generate warning flags based on individual engine results."""
        flags = []

        if alignment_conf < 0.70:
            flags.append("low_alignment_confidence")

        if omr_conf > 0 and omr_conf < 0.70:
            flags.append("low_omr_confidence")

        # Check for ambiguous OMR questions
        omr_data = input_data.get("omr_data", {})
        ambiguous_count = omr_data.get("ambiguous_count", 0)
        if ambiguous_count > 0:
            flags.append(f"ambiguous_omr_x{ambiguous_count}")

        if htr_conf > 0 and htr_conf < 0.60:
            flags.append("low_htr_confidence")

        if judge_conf > 0 and judge_conf < 0.50:
            flags.append("low_judge_confidence")

        # Check for barcode issues
        layout_data = input_data.get("layout_data", {})
        if layout_data and not layout_data.get("barcode_value"):
            flags.append("no_barcode_detected")

        return flags
