"""
PaddleOCR HTR Provider — استخراج النص العربي بسرعة.

يستخدم PaddleOCR المثبت مسبقاً في النظام لاستخراج النصوص العربية
دون الحاجة لتنزيل نماذج ضخمة (يعتمد على DBNet + CRNN).
"""

import logging
import time
import numpy as np

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.htr.paddle")


class PaddleHTREngine(BaseEngine):
    """محرك استخراج النصوص باستخدام PaddleOCR (سريع ويدعم العربية)."""

    def __init__(self, **kwargs):
        self._paddle_ocr = None
        super().__init__(**kwargs)

    @property
    def engine_name(self) -> str:
        return "htr"

    def _init_paddle(self):
        if self._paddle_ocr is None:
            import os
            os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
            from paddleocr import PaddleOCR
            # Disable detection, only use recognition since regions are pre-cropped
            self._paddle_ocr = PaddleOCR(lang="ar", use_angle_cls=False)

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        regions = input_data.get("regions", [])
        if not regions:
            return EngineResult(
                engine_name=self.engine_name,
                status="skipped",
                confidence=1.0,
                data={"message": "No regions to process"},
                provider_used="paddle",
            )

        try:
            self._init_paddle()
        except Exception as e:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=[f"Failed to init PaddleOCR: {str(e)}"],
            )

        question_results = []
        confidences = []

        for region_data in regions:
            q_id = region_data.get("question_id", 0)
            image = region_data.get("image")

            if image is None or image.size == 0:
                continue

            region_start = time.perf_counter()
            
            # --- Upscale small images for better OCR ---
            h, w = image.shape[:2]
            max_dim = max(h, w)
            if max_dim < 800:
                scale = 800 / max_dim
                new_w, new_h = int(w * scale), int(h * scale)
                import cv2
                processed_image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
            else:
                processed_image = image

            # PaddleOCR v3.3+ API uses predict()
            predictions = self._paddle_ocr.predict(processed_image)
            
            extracted_texts = []
            word_confidences = []
            
            if predictions:
                for ocr_result in predictions:
                    texts = ocr_result.get("rec_texts", [])
                    scores = ocr_result.get("rec_scores", [])
                    
                    for i, text in enumerate(texts):
                        conf = float(scores[i]) if i < len(scores) else 0.9
                        extracted_texts.append(text)
                        word_confidences.append({"word": text, "confidence": conf})

            combined_text = "\n".join(extracted_texts).strip()
            avg_conf = sum(w["confidence"] for w in word_confidences) / max(len(word_confidences), 1)

            processing_time = (time.perf_counter() - region_start) * 1000

            q_result = {
                "question_id": q_id,
                "extracted_text": combined_text,
                "word_confidences": word_confidences,
                "overall_confidence": round(avg_conf, 4),
                "language_detected": "arabic",
                "is_empty": not bool(combined_text),
                "ink_density": 0.0,
                "model_used": "paddle_ocr_v5",
                "processing_time_ms": round(processing_time, 2),
                "preprocessing": {},
                "strategy_used": "paddle_ocr",
            }
            question_results.append(q_result)
            confidences.append(avg_conf)

        avg_confidence = sum(confidences) / max(len(confidences), 1)
        questions_with_text = sum(1 for q in question_results if not q["is_empty"])

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=round(avg_confidence, 4),
            data={
                "questions": question_results,
                "total_questions": len(regions),
                "questions_with_text": questions_with_text,
                "questions_empty": len(regions) - questions_with_text,
            },
            provider_used="paddle",
        )
