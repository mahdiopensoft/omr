"""
TrOCR HTR Provider — استخراج النص اليدوي باستخدام Microsoft TrOCR.

Pipeline:
  Aligned Image
       ↓
  Template regions (essay_regions)
       ↓
  For each essay question:
     → Crop region from image
     → Detect if region is empty (ink density check)
     → Pre-process (grayscale, denoise, binarize)
     → Segment into lines (horizontal projection)
     → For each line:
        → Run TrOCR inference
        → Get word-level confidences
     → Combine lines into full answer text
       ↓
  Output: extracted_text + word_confidences + language_detected

Models:
  - English: microsoft/trocr-base-handwritten
  - Arabic:  could use HATFormer or custom fine-tuned model
"""

import logging
import os
import time
import uuid

import cv2
import numpy as np

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.htr")


class TrOCREngine(BaseEngine):
    """
    Handwritten Text Recognition using TrOCR (Transformer OCR).

    Supports:
    - English handwriting (microsoft/trocr-base-handwritten)
    - Arabic handwriting (via HATFormer or fine-tuned model)
    - Line segmentation for multi-line answers
    """

    def __init__(self, **kwargs):
        super().__init__()
        self._model = None
        self._processor = None
        self._model_name = kwargs.get("model_name", "microsoft/trocr-base-handwritten")
        self._device = kwargs.get("device", "cpu")

    @property
    def engine_name(self) -> str:
        return "htr"

    def _load_model(self):
        """Lazy-load the TrOCR model (heavy, only load when needed)."""
        if self._model is not None:
            return

        try:
            from transformers import TrOCRProcessor, VisionEncoderDecoderModel

            logger.info("Loading TrOCR model: %s on %s", self._model_name, self._device)
            self._processor = TrOCRProcessor.from_pretrained(self._model_name)
            self._model = VisionEncoderDecoderModel.from_pretrained(self._model_name)

            if self._device == "cuda":
                import torch
                if torch.cuda.is_available():
                    self._model = self._model.to("cuda")
                    logger.info("TrOCR loaded on GPU")
                else:
                    logger.warning("CUDA not available, falling back to CPU")
            else:
                logger.info("TrOCR loaded on CPU")

        except ImportError:
            logger.error("transformers library not installed")
            raise RuntimeError(
                "TrOCR requires: pip install transformers torch pillow"
            )

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Extract handwritten text from all essay regions.

        Args:
            input_data: {"image_path": path to aligned image}
            context: {"template": {...with essay_regions...}}
        """
        regions = input_data.get("regions", [])
        if not regions:
            return EngineResult(
                engine_name=self.engine_name,
                status="skipped",
                confidence=1.0,
                data={"message": "No regions provided to HTR"},
                provider_used="trocr",
            )

        # Load model (lazy)
        try:
            self._load_model()
        except RuntimeError as e:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=[str(e)],
            )

        # Process each essay region
        question_results = []
        confidences = []

        for region_data in regions:
            q_id = region_data.get("question_id", 0)
            roi = region_data.get("image")
            
            if roi is None or roi.size == 0:
                q_result = self._empty_result(q_id, {})
            else:
                q_result = self._process_region(roi, q_id)
                
            question_results.append(q_result)
            confidences.append(q_result["overall_confidence"])

        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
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
            provider_used="trocr",
        )

    def _process_region(self, roi: np.ndarray, question_id: int) -> dict:
        """
        Process a single pre-cropped essay region — extract text.

        Steps:
        1. Check if empty
        2. Segment into lines
        3. Run TrOCR on each line
        4. Combine results
        """
        if roi is None or roi.size == 0:
            return self._empty_result(question_id, {})

        # Check if region is empty (low ink density)
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY_INV)
        ink_density = cv2.countNonZero(binary) / binary.size

        if ink_density < 0.01:
            # Less than 1% ink = empty region
            return self._empty_result(question_id, {})

        # Segment into lines using horizontal projection
        lines = self._segment_lines(gray)

        if not lines:
            # Fallback: process entire region as one block
            lines = [(0, 0, roi.shape[1], roi.shape[0])]

        # Process each line with TrOCR
        all_text = []
        all_word_confidences = []

        for lx, ly, lw, lh in lines:
            line_roi = roi[ly:ly+lh, lx:lx+lw]
            if line_roi.size == 0:
                continue

            text, word_confs = self._recognize_line(line_roi)
            if text.strip():
                all_text.append(text.strip())
                all_word_confidences.extend(word_confs)

        full_text = " ".join(all_text)

        # Calculate overall confidence
        if all_word_confidences:
            overall_conf = sum(wc["confidence"] for wc in all_word_confidences) / len(all_word_confidences)
        else:
            overall_conf = 0.0

        # Detect language
        language = self._detect_language(full_text)

        # Save region image
        output_dir = "/tmp"
        region_filename = f"htr_q{question_id}_{uuid.uuid4().hex[:6]}.png"
        region_path = os.path.join(output_dir, region_filename)

        if region_path:
            try:
                cv2.imwrite(region_path, roi)
            except Exception:
                region_path = ""

        return {
            "question_id": question_id,
            "extracted_text": full_text,
            "word_confidences": all_word_confidences,
            "overall_confidence": round(overall_conf, 4),
            "language_detected": language,
            "is_empty": not bool(full_text.strip()),
            "region_coordinates": {},
            "lines_detected": len(lines),
            "ink_density": round(ink_density, 4),
        }

    def _segment_lines(self, gray: np.ndarray) -> list:
        """
        Segment text into individual lines using horizontal projection profile.

        Returns: list of (x, y, width, height) for each line.
        """
        _, binary = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY_INV)

        # Horizontal projection: sum of black pixels per row
        h_proj = np.sum(binary, axis=1)

        # Find line boundaries (transitions from empty to text)
        threshold = gray.shape[1] * 0.5  # At least 0.5% of width
        in_line = False
        lines = []
        line_start = 0

        for i, val in enumerate(h_proj):
            if val > threshold and not in_line:
                in_line = True
                line_start = i
            elif val <= threshold and in_line:
                in_line = False
                line_height = i - line_start
                if line_height > 10:  # Minimum line height
                    # Add padding
                    pad = 5
                    y1 = max(0, line_start - pad)
                    y2 = min(gray.shape[0], i + pad)
                    lines.append((0, y1, gray.shape[1], y2 - y1))

        # Handle last line
        if in_line:
            line_height = len(h_proj) - line_start
            if line_height > 10:
                lines.append((0, max(0, line_start - 5), gray.shape[1], line_height + 10))

        return lines

    def _recognize_line(self, line_image: np.ndarray) -> tuple:
        """
        Run TrOCR inference on a single line image.

        Returns:
            (text, word_confidences)
        """
        from PIL import Image

        # Convert to PIL Image (RGB)
        if len(line_image.shape) == 2:
            pil_image = Image.fromarray(line_image).convert("RGB")
        else:
            pil_image = Image.fromarray(cv2.cvtColor(line_image, cv2.COLOR_BGR2RGB))

        # Preprocess
        pixel_values = self._processor(
            images=pil_image, return_tensors="pt"
        ).pixel_values

        if self._device == "cuda":
            import torch
            if torch.cuda.is_available():
                pixel_values = pixel_values.to("cuda")

        # Generate with scores
        import torch
        with torch.no_grad():
            outputs = self._model.generate(
                pixel_values,
                max_new_tokens=128,
                return_dict_in_generate=True,
                output_scores=True,
            )

        # Decode text
        generated_ids = outputs.sequences
        text = self._processor.batch_decode(generated_ids, skip_special_tokens=True)[0]

        # Calculate per-token confidence
        word_confidences = []
        if hasattr(outputs, "scores") and outputs.scores:
            import torch.nn.functional as F
            for i, score in enumerate(outputs.scores):
                probs = F.softmax(score, dim=-1)
                max_prob = probs.max().item()
                token_id = generated_ids[0, i + 1].item() if i + 1 < generated_ids.shape[1] else 0
                token_text = self._processor.decode([token_id], skip_special_tokens=True).strip()
                if token_text:
                    word_confidences.append({
                        "word": token_text,
                        "confidence": round(max_prob, 4),
                    })

        # If no per-token confidence, use uniform
        if not word_confidences and text.strip():
            for word in text.split():
                word_confidences.append({"word": word, "confidence": 0.5})

        return text, word_confidences

    def _detect_language(self, text: str) -> str:
        """Simple language detection based on character ranges."""
        if not text:
            return "unknown"
        arabic_count = sum(1 for c in text if '\u0600' <= c <= '\u06FF')
        latin_count = sum(1 for c in text if 'a' <= c.lower() <= 'z')
        total = arabic_count + latin_count
        if total == 0:
            return "unknown"
        if arabic_count / total > 0.5:
            return "arabic"
        return "english"

    def _empty_result(self, question_id: int, region: dict) -> dict:
        """Return empty result for blank regions."""
        return {
            "question_id": question_id,
            "extracted_text": "",
            "word_confidences": [],
            "overall_confidence": 1.0,
            "language_detected": "unknown",
            "is_empty": True,
            "region_coordinates": region,
            "lines_detected": 0,
            "ink_density": 0.0,
        }
