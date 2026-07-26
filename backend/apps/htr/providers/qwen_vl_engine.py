"""
Qwen-VL HTR Provider — استخراج النص بالذكاء الاصطناعي.

بعد التفكيك الهيكلي (SRP):
  ❌ لا يقص المناطق (RegionExtractor)
  ❌ لا يكشف الفارغ (ContentClassifier)
  ❌ لا يقرر OMR أو HTR (ModalityRouter)

  ✅ يستقبل صور numpy مقصوصة ومُصنّفة
  ✅ يعالجها (Preprocessing)
  ✅ يختار الاستراتيجية
  ✅ يشغّل VLM
  ✅ ينظف المخرجات
  ✅ يحسب الثقة

Input Contract (من الـ Orchestrator):
  {
    "regions": [
      {"question_id": 1, "image": np.ndarray (BGR), "language": "arabic"},
      {"question_id": 2, "image": np.ndarray (BGR), "language": "auto"},
    ]
  }

Output Contract:
  EngineResult.data = {
    "questions": [
      {
        "question_id": 1,
        "extracted_text": "...",
        "overall_confidence": 0.87,
        "language_detected": "arabic",
        "preprocessing": {...},
        "strategy_used": "full_region",
        ...
      }
    ]
  }

Models (swappable):
  - sherif1313/Arabic-English-handwritten-OCR-v3 (default, Arabic-optimized)
  - Qwen/Qwen2.5-VL-3B-Instruct (general)
"""

import logging
import os
import time

import cv2
import numpy as np

from core.base_engine import BaseEngine, EngineResult
from apps.htr.preprocessing import ImagePreprocessor

logger = logging.getLogger("apps.htr")


# ------------------------------------------------------------------
# OCR Prompts — مطابقة لإعدادات sherif1313/v3 الرسمية
# ------------------------------------------------------------------

ARABIC_OCR_PROMPT = (
    "ارجو استخراج النص العربي كاملاً من هذه الصورة "
    "من البداية الى النهاية بدون اي اختصار ودون ذيادة او حذف. "
    "اقرأ كل المحتوى النصي الموجود في الصورة:"
)

ENGLISH_OCR_PROMPT = (
    "Extract ALL handwritten text from this image exactly as written. "
    "Output ONLY the raw text, preserving line breaks. "
    "Do NOT add any explanation or formatting."
)

PRIMARY_OCR_PROMPT = (
    "Extract ALL handwritten text from this image exactly as written. "
    "Preserve the original language (Arabic, English, or mixed). "
    "Preserve line breaks. Write math formulas in plain text. "
    "Output ONLY the raw extracted text."
)

LINE_OCR_PROMPT = (
    "Extract the handwritten text from this single line image. "
    "Output only the text, nothing else."
)


class QwenVLEngine(BaseEngine):
    """
    محرك استخراج النص — مسؤول فقط عن VLM inference.

    Single Responsibility:
      يستقبل صورة numpy مقصوصة → يعالجها → يشغل النموذج → يرجع النص.

    لا يعرف من أين أتت الصورة ولا ماذا يحدث بعده.
    """

    def __init__(self, **kwargs):
        self._model_name = kwargs.get(
            "model_name", "sherif1313/Arabic-English-handwritten-OCR-v3"
        )
        self._device = kwargs.get("device", "auto")
        self._max_new_tokens = kwargs.get("max_new_tokens", 512)
        self._min_new_tokens = kwargs.get("min_new_tokens", 50)
        self._temperature = kwargs.get("temperature", 0.1)
        self._repetition_penalty = kwargs.get("repetition_penalty", 1.1)
        self._save_debug = kwargs.get("save_debug", False)
        self._debug_dir = kwargs.get("debug_dir", "")

        self._model = None
        self._processor = None

        # Preprocessing pipeline
        self._preprocessor = ImagePreprocessor(
            denoise=True,
            enhance_contrast=True,
            binarize=True,
            deskew=True,
            clean_morphology=True,
            remove_borders=True,
            segment_lines=True,
            save_debug=self._save_debug,
            debug_dir=self._debug_dir,
        )

        super().__init__(**kwargs)

    @property
    def engine_name(self) -> str:
        return "htr"

    # ------------------------------------------------------------------
    # Model Loading
    # ------------------------------------------------------------------

    def _load_model(self):
        """Load model via ModelManager singleton."""
        if self._model is not None:
            return

        try:
            from apps.htr.model_manager import get_model_manager

            manager = get_model_manager()
            self._model, self._processor = manager.get_qwen_vl(
                model_name=self._model_name
            )
            logger.info("QwenVL model ready: %s", self._model_name)

        except ImportError as e:
            raise RuntimeError(
                f"Missing dependencies for Qwen-VL: {e}. "
                "Install: pip install transformers torch qwen-vl-utils"
            )
        except Exception as e:
            raise RuntimeError(f"Qwen-VL model loading failed: {e}")

    # ------------------------------------------------------------------
    # Main Processing — يستقبل صور numpy فقط
    # ------------------------------------------------------------------

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        استخراج النص من مناطق مقصوصة مسبقاً.

        Args:
            input_data: {
                "regions": [
                    {
                        "question_id": 1,
                        "image": np.ndarray (BGR),
                        "language": "arabic" | "english" | "auto",
                    },
                ]
            }

        Returns:
            EngineResult مع نص مستخرج لكل سؤال.
        """
        regions = input_data.get("regions", [])

        if not regions:
            return EngineResult(
                engine_name=self.engine_name,
                status="skipped",
                confidence=1.0,
                data={"message": "No regions to process"},
                provider_used="qwen_vl",
            )

        try:
            self._load_model()
        except RuntimeError as e:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=[str(e)],
            )

        question_results = []
        confidences = []

        for region_data in regions:
            q_id = region_data.get("question_id", 0)
            image = region_data.get("image")
            language = region_data.get("language", "auto")

            if image is None or image.size == 0:
                question_results.append(self._empty_result(q_id))
                continue

            q_result = self._process_single_region(image, q_id, language)
            question_results.append(q_result)
            confidences.append(q_result["overall_confidence"])

        avg_confidence = (
            sum(confidences) / len(confidences) if confidences else 0.0
        )
        questions_with_text = sum(
            1 for q in question_results if not q["is_empty"]
        )

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=round(avg_confidence, 4),
            data={
                "questions": question_results,
                "total_questions": len(regions),
                "questions_with_text": questions_with_text,
                "questions_empty": len(regions) - questions_with_text,
                "model_used": self._model_name,
            },
            provider_used="qwen_vl",
        )

    # ------------------------------------------------------------------
    # Single Region Processing
    # ------------------------------------------------------------------

    def _process_single_region(
        self,
        image: np.ndarray,
        question_id: int,
        language: str = "auto",
    ) -> dict:
        """
        معالجة منطقة واحدة مقصوصة مسبقاً.

        Steps:
        1. Deep Preprocessing (9 stages)
        2. Strategy Selection (based on quality)
        3. VLM Inference
        4. Post-processing + Confidence
        """
        region_start = time.perf_counter()

        # Compute ink density (for confidence calculation)
        gray_check = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        _, binary_check = cv2.threshold(gray_check, 180, 255, cv2.THRESH_BINARY_INV)
        ink_density = cv2.countNonZero(binary_check) / max(binary_check.size, 1)

        # --- Step 1: Deep Preprocessing ---
        prep_result = self._preprocessor.process(image)

        # --- Step 2: Strategy Selection ---
        strategy = self._select_strategy(prep_result)

        # --- Step 3: Select prompt ---
        prompt = self._select_prompt(language)

        # --- Step 4: VLM Inference ---
        if strategy == "full_region":
            enhanced = self._prepare_for_vlm(prep_result.processed_image)
            text, raw_confidence = self._run_vlm_inference(enhanced, prompt)

        elif strategy == "per_line":
            text, raw_confidence = self._recognize_per_line(
                prep_result.lines, prep_result.processed_image
            )

        elif strategy == "dual":
            enhanced = self._prepare_for_vlm(prep_result.processed_image)
            text_full, conf_full = self._run_vlm_inference(enhanced, prompt)
            text_lines, conf_lines = self._recognize_per_line(
                prep_result.lines, prep_result.processed_image
            )
            if len(text_full.strip()) >= len(text_lines.strip()):
                text, raw_confidence = text_full, conf_full
            else:
                text, raw_confidence = text_lines, conf_lines
        else:
            text = ""
            raw_confidence = 0.1

        # --- Step 5: Post-Processing ---
        cleaned_text = self._clean_output(text)
        detected_lang = self._detect_language(cleaned_text)

        # --- Step 6: Confidence ---
        confidence = self._compute_final_confidence(
            raw_confidence, prep_result.quality_score,
            ink_density, cleaned_text
        )

        processing_time = (time.perf_counter() - region_start) * 1000

        return {
            "question_id": question_id,
            "extracted_text": cleaned_text,
            "word_confidences": self._build_word_confidences(
                cleaned_text, confidence
            ),
            "overall_confidence": round(confidence, 4),
            "language_detected": detected_lang,
            "is_empty": not bool(cleaned_text.strip()),
            "ink_density": round(ink_density, 4),
            "model_used": self._model_name,
            "processing_time_ms": round(processing_time, 2),
            "preprocessing": prep_result.to_dict(),
            "strategy_used": strategy,
        }

    # ------------------------------------------------------------------
    # Strategy Selection
    # ------------------------------------------------------------------

    def _select_strategy(self, prep_result) -> str:
        """اختيار استراتيجية التعرف بناءً على جودة الصورة."""
        quality = prep_result.quality_score
        num_lines = len(prep_result.lines)

        if quality >= 0.7:
            return "full_region"
        elif quality >= 0.4:
            if num_lines > 1:
                return "dual"
            return "full_region"
        else:
            if num_lines > 0:
                return "per_line"
            return "needs_review"

    # ------------------------------------------------------------------
    # VLM Inference
    # ------------------------------------------------------------------

    def _prepare_for_vlm(self, gray_image: np.ndarray) -> np.ndarray:
        """تحويل grayscale → BGR للـ VLM."""
        if len(gray_image.shape) == 2:
            return cv2.cvtColor(gray_image, cv2.COLOR_GRAY2BGR)
        return gray_image

    def _enhance_image_quality(self, image: np.ndarray) -> np.ndarray:
        """Upscale صور صغيرة (< 800px) — من توصيات sherif1313."""
        h, w = image.shape[:2]
        max_dim = max(h, w)
        if max_dim < 800:
            scale = 800 / max_dim
            new_w, new_h = int(w * scale), int(h * scale)
            image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
            logger.debug("Image upscaled: %dx%d → %dx%d", w, h, new_w, new_h)
        return image

    def _select_prompt(self, language: str = "auto") -> str:
        """اختيار prompt حسب اللغة."""
        if language == "arabic":
            return ARABIC_OCR_PROMPT
        elif language == "english":
            return ENGLISH_OCR_PROMPT
        return PRIMARY_OCR_PROMPT

    def _run_vlm_inference(self, image: np.ndarray, prompt: str) -> tuple:
        """
        VLM inference — بإعدادات sherif1313 الرسمية.

        Returns: (extracted_text, confidence)
        """
        import torch
        from PIL import Image as PILImage

        image = self._enhance_image_quality(image)
        pil_image = PILImage.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": pil_image},
                    {"type": "text", "text": prompt},
                ],
            }
        ]

        text = self._processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )

        try:
            from qwen_vl_utils import process_vision_info
            image_inputs, video_inputs = process_vision_info(messages)
        except ImportError:
            image_inputs = [pil_image]
            video_inputs = None

        inputs = self._processor(
            text=[text],
            images=image_inputs,
            videos=video_inputs,
            padding=True,
            return_tensors="pt",
        )

        if hasattr(self._model, "device"):
            inputs = inputs.to(self._model.device)

        with torch.no_grad():
            generated_ids = self._model.generate(
                **inputs,
                max_new_tokens=self._max_new_tokens,
                min_new_tokens=self._min_new_tokens,
                do_sample=False,
                temperature=self._temperature,
                top_p=0.1,
                repetition_penalty=self._repetition_penalty,
                pad_token_id=self._processor.tokenizer.eos_token_id,
                eos_token_id=self._processor.tokenizer.eos_token_id,
                num_return_sequences=1,
            )

        input_len = inputs.input_ids.shape[1]
        output_text = self._processor.batch_decode(
            generated_ids[:, input_len:],
            skip_special_tokens=True,
            clean_up_tokenization_spaces=True,
        )[0]

        confidence = self._estimate_raw_confidence(output_text, generated_ids)
        return output_text.strip(), confidence

    def _recognize_per_line(self, lines: list, full_gray: np.ndarray) -> tuple:
        """التعرف سطراً بسطر."""
        if not lines:
            enhanced = self._prepare_for_vlm(full_gray)
            return self._run_vlm_inference(enhanced, PRIMARY_OCR_PROMPT)

        all_texts = []
        all_confidences = []

        for line_img in lines:
            line_bgr = self._prepare_for_vlm(line_img)
            text, conf = self._run_vlm_inference(line_bgr, LINE_OCR_PROMPT)
            if text.strip():
                all_texts.append(text.strip())
                all_confidences.append(conf)

        combined_text = "\n".join(all_texts)
        avg_conf = (
            sum(all_confidences) / len(all_confidences)
            if all_confidences else 0.0
        )
        return combined_text, avg_conf

    # ------------------------------------------------------------------
    # Post-Processing
    # ------------------------------------------------------------------

    def _clean_output(self, raw_text: str) -> str:
        """تنظيف مخرجات VLM."""
        text = raw_text.strip()
        artifacts = [
            "Here is the extracted text:",
            "The text in the image reads:",
            "The handwritten text says:",
            "The text reads:",
            "I can see:",
            "النص المكتوب هو:",
            "النص في الصورة:",
            "النص المكتوب:",
            "```",
            "---",
        ]
        for artifact in artifacts:
            text = text.replace(artifact, "").strip()

        if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
            text = text[1:-1].strip()

        text = text.replace("**", "").replace("__", "")
        return text

    def _estimate_raw_confidence(self, text: str, generated_ids) -> float:
        """تقدير ثقة أولية."""
        if not text.strip():
            return 0.0
        confidence = 0.85
        if len(text) < 3:
            confidence -= 0.15
        words = text.split()
        if len(words) > 3:
            unique_ratio = len(set(words)) / len(words)
            if unique_ratio < 0.3:
                confidence -= 0.40
            elif unique_ratio < 0.5:
                confidence -= 0.15
        return max(0.0, min(1.0, confidence))

    def _compute_final_confidence(
        self, raw_confidence, quality_score, ink_density, text
    ) -> float:
        """ثقة نهائية = 0.5×model + 0.3×quality + 0.2×ink."""
        confidence = (
            raw_confidence * 0.50
            + quality_score * 0.30
            + min(ink_density * 10, 1.0) * 0.20
        )
        if text and ink_density > 0:
            chars_per_ink = len(text) / (ink_density * 1000)
            if chars_per_ink > 5:
                confidence *= 0.7
        return max(0.0, min(1.0, confidence))

    def _detect_language(self, text: str) -> str:
        """كشف اللغة بناءً على Unicode."""
        if not text:
            return "unknown"
        arabic = sum(
            1 for c in text
            if '\u0600' <= c <= '\u06FF'
            or '\u0750' <= c <= '\u077F'
            or '\u08A0' <= c <= '\u08FF'
            or '\uFB50' <= c <= '\uFDFF'
            or '\uFE70' <= c <= '\uFEFF'
        )
        latin = sum(1 for c in text if 'a' <= c.lower() <= 'z')
        digit = sum(1 for c in text if c.isdigit())
        total = arabic + latin
        if total == 0:
            return "numeric" if digit > 0 else "unknown"
        if arabic / total > 0.5:
            return "arabic"
        if latin / total > 0.5:
            return "english"
        return "mixed"

    def _build_word_confidences(self, text: str, overall_conf: float) -> list:
        """بناء قائمة ثقة لكل كلمة."""
        if not text.strip():
            return []
        return [
            {"word": w, "confidence": round(overall_conf, 4)}
            for w in text.split()
        ]

    def _empty_result(self, question_id: int) -> dict:
        """نتيجة لمنطقة بدون صورة."""
        return {
            "question_id": question_id,
            "extracted_text": "",
            "word_confidences": [],
            "overall_confidence": 1.0,
            "language_detected": "unknown",
            "is_empty": True,
            "ink_density": 0.0,
            "model_used": self._model_name,
            "processing_time_ms": 0.0,
            "preprocessing": {},
            "strategy_used": "empty",
        }
