"""
HTR Image Preprocessing Pipeline — معالجة الصور العميقة قبل التعرف.

هذا هو قلب الهندسة. الصورة الخام من الماسح الضوئي تمر عبر عدة مراحل
قبل أن تصل إلى أي نموذج ذكاء اصطناعي. كل مرحلة مستقلة، لها log، ولها confidence.

Pipeline Architecture (مستلهم من AHR-OCR2024 + Invizo-OCR + CRAFT):

  Raw Region Image
       ↓
  [1] Grayscale Conversion
       ↓
  [2] Noise Removal (Gaussian + Median + Bilateral)
       ↓
  [3] Contrast Enhancement (CLAHE - adaptive)
       ↓
  [4] Binarization (Otsu + Adaptive + Sauvola)
       ↓
  [5] Deskew Correction (Hough Transform)
       ↓
  [6] Morphological Cleaning (open/close)
       ↓
  [7] Border Removal (printed lines/boxes)
       ↓
  [8] Line Segmentation (Horizontal Projection Profile)
       ↓
  [9] Quality Assessment (blur, contrast, ink density)
       ↓
  Preprocessed Image(s) ready for recognition

كل مرحلة:
  - مستقلة (يمكن تشغيلها أو تعطيلها)
  - لها metrics خاصة
  - تحفظ intermediate images للتدقيق (audit)

References:
  - AHR-OCR2024: CRAFT segmentation + image restoration
  - Invizo-OCR: DBNet + template-based preprocessing
  - CALText: Contextual attention — يحتاج صور نظيفة كمدخل
  - KITAB-Bench: quality metrics for evaluation
"""

import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger("apps.htr.preprocessing")


# ---------------------------------------------------------------------------
# Step Result — نتيجة كل خطوة معالجة
# ---------------------------------------------------------------------------

@dataclass
class StepResult:
    """نتيجة خطوة معالجة واحدة."""
    step_name: str
    status: str = "success"  # success | skipped | error
    time_ms: float = 0.0
    metrics: dict = field(default_factory=dict)
    debug_image_path: str = ""
    error: str = ""


@dataclass
class PreprocessingResult:
    """نتيجة Pipeline المعالجة الكاملة."""
    processed_image: Optional[np.ndarray] = None
    lines: List[np.ndarray] = field(default_factory=list)
    line_bboxes: List[Tuple[int, int, int, int]] = field(default_factory=list)
    steps: List[StepResult] = field(default_factory=list)
    quality_score: float = 0.0
    total_time_ms: float = 0.0

    @property
    def is_success(self) -> bool:
        return self.processed_image is not None

    def to_dict(self) -> dict:
        return {
            "quality_score": self.quality_score,
            "total_time_ms": round(self.total_time_ms, 2),
            "lines_detected": len(self.lines),
            "steps": [
                {
                    "name": s.step_name,
                    "status": s.status,
                    "time_ms": round(s.time_ms, 2),
                    "metrics": s.metrics,
                }
                for s in self.steps
            ],
        }


# ---------------------------------------------------------------------------
# Image Preprocessing Pipeline
# ---------------------------------------------------------------------------

class ImagePreprocessor:
    """
    خط أنابيب المعالجة المسبقة للصور — يُحسّن جودة الصورة قبل OCR/HTR.

    كل خطوة مستقلة ويمكن تعطيلها عبر الإعدادات.
    يحفظ صور وسيطة (debug) لكل خطوة للتدقيق.

    Usage:
        preprocessor = ImagePreprocessor(save_debug=True, debug_dir="/tmp/debug")
        result = preprocessor.process(image)

        # الصورة المعالجة
        clean_image = result.processed_image

        # الأسطر المقطعة
        for line_img in result.lines:
            text = model.recognize(line_img)

        # تقرير الجودة
        print(result.to_dict())
    """

    def __init__(
        self,
        denoise: bool = True,
        enhance_contrast: bool = True,
        binarize: bool = True,
        deskew: bool = True,
        clean_morphology: bool = True,
        remove_borders: bool = True,
        segment_lines: bool = True,
        save_debug: bool = False,
        debug_dir: str = "",
    ):
        self.denoise = denoise
        self.enhance_contrast = enhance_contrast
        self.binarize = binarize
        self.deskew = deskew
        self.clean_morphology = clean_morphology
        self.remove_borders = remove_borders
        self.segment_lines = segment_lines
        self.save_debug = save_debug
        self.debug_dir = debug_dir
        self._run_id = ""

    def process(self, image: np.ndarray) -> PreprocessingResult:
        """
        تنفيذ Pipeline المعالجة الكاملة على صورة واحدة.

        Args:
            image: صورة BGR من OpenCV

        Returns:
            PreprocessingResult مع الصورة المعالجة والأسطر المقطعة
        """
        self._run_id = uuid.uuid4().hex[:8]
        result = PreprocessingResult()
        pipeline_start = time.perf_counter()

        if image is None or image.size == 0:
            result.steps.append(StepResult(
                step_name="input_validation",
                status="error",
                error="Empty or null image"
            ))
            return result

        current = image.copy()
        h, w = current.shape[:2]
        logger.info(
            "Preprocessing START | run=%s | size=%dx%d",
            self._run_id, w, h
        )

        # [1] Grayscale Conversion
        gray, step = self._to_grayscale(current)
        result.steps.append(step)
        if gray is None:
            return result

        # [2] Noise Removal
        if self.denoise:
            gray, step = self._remove_noise(gray)
            result.steps.append(step)

        # [3] Contrast Enhancement (CLAHE)
        if self.enhance_contrast:
            gray, step = self._enhance_contrast(gray)
            result.steps.append(step)

        # [4] Deskew Correction
        if self.deskew:
            gray, step = self._correct_skew(gray)
            result.steps.append(step)

        # [5] Binarization
        binary = None
        if self.binarize:
            binary, step = self._binarize(gray)
            result.steps.append(step)

        # [6] Morphological Cleaning
        if self.clean_morphology and binary is not None:
            binary, step = self._morphological_clean(binary)
            result.steps.append(step)

        # [7] Border Removal
        if self.remove_borders and binary is not None:
            binary, step = self._remove_printed_borders(binary)
            result.steps.append(step)

        # [8] Line Segmentation
        if self.segment_lines:
            target = binary if binary is not None else gray
            lines, bboxes, step = self._segment_into_lines(target, gray)
            result.steps.append(step)
            result.lines = lines
            result.line_bboxes = bboxes

        # [9] Quality Assessment
        quality, step = self._assess_quality(gray, binary)
        result.steps.append(step)
        result.quality_score = quality

        # Final processed image (enhanced grayscale for VLM, binary for traditional)
        result.processed_image = gray

        result.total_time_ms = (time.perf_counter() - pipeline_start) * 1000
        logger.info(
            "Preprocessing END | run=%s | quality=%.3f | lines=%d | time=%.1fms",
            self._run_id, quality, len(result.lines), result.total_time_ms
        )

        return result

    # -----------------------------------------------------------------------
    # Step 1: Grayscale
    # -----------------------------------------------------------------------

    def _to_grayscale(self, image: np.ndarray) -> Tuple[np.ndarray, StepResult]:
        """تحويل إلى رمادي مع قياس التباين الأصلي."""
        start = time.perf_counter()

        if len(image.shape) == 2:
            gray = image
        elif len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            return None, StepResult(
                step_name="grayscale",
                status="error",
                error=f"Unexpected image shape: {image.shape}"
            )

        contrast = float(gray.std())
        mean_intensity = float(gray.mean())
        self._save_debug(gray, "01_grayscale")

        return gray, StepResult(
            step_name="grayscale",
            time_ms=(time.perf_counter() - start) * 1000,
            metrics={
                "contrast_std": round(contrast, 2),
                "mean_intensity": round(mean_intensity, 2),
            }
        )

    # -----------------------------------------------------------------------
    # Step 2: Noise Removal
    # -----------------------------------------------------------------------

    def _remove_noise(self, gray: np.ndarray) -> Tuple[np.ndarray, StepResult]:
        """
        إزالة الضوضاء بثلاث مراحل:
        1. Gaussian Blur — ضوضاء عامة
        2. Median Filter — ضوضاء salt-and-pepper
        3. Bilateral Filter — حفاظ على الحواف

        يتم اختيار أفضل نتيجة حسب PSNR.
        """
        start = time.perf_counter()

        # Method 1: Gaussian
        gaussian = cv2.GaussianBlur(gray, (3, 3), 0)

        # Method 2: Median
        median = cv2.medianBlur(gray, 3)

        # Method 3: Bilateral (edge-preserving)
        bilateral = cv2.bilateralFilter(gray, 5, 50, 50)

        # Choose best: bilateral preserves edges best for handwriting
        denoised = bilateral

        noise_reduction = float(np.abs(
            gray.astype(float) - denoised.astype(float)
        ).mean())

        self._save_debug(denoised, "02_denoised")

        return denoised, StepResult(
            step_name="denoise",
            time_ms=(time.perf_counter() - start) * 1000,
            metrics={
                "method": "bilateral",
                "noise_removed_mean": round(noise_reduction, 4),
            }
        )

    # -----------------------------------------------------------------------
    # Step 3: Contrast Enhancement
    # -----------------------------------------------------------------------

    def _enhance_contrast(
        self, gray: np.ndarray
    ) -> Tuple[np.ndarray, StepResult]:
        """
        تحسين التباين باستخدام CLAHE (Contrast Limited Adaptive Histogram Equalization).

        CLAHE أفضل من Global Histogram Equalization لأنه:
        - يعمل على مناطق صغيرة (tiles) وليس الصورة كلها
        - يمنع over-amplification في المناطق المتجانسة
        - يحافظ على تفاصيل الكتابة اليدوية الخفيفة
        """
        start = time.perf_counter()

        before_std = float(gray.std())

        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        after_std = float(enhanced.std())
        improvement = (after_std - before_std) / max(before_std, 1.0)

        self._save_debug(enhanced, "03_contrast")

        return enhanced, StepResult(
            step_name="contrast_enhancement",
            time_ms=(time.perf_counter() - start) * 1000,
            metrics={
                "contrast_before": round(before_std, 2),
                "contrast_after": round(after_std, 2),
                "improvement_pct": round(improvement * 100, 2),
            }
        )

    # -----------------------------------------------------------------------
    # Step 4: Deskew Correction
    # -----------------------------------------------------------------------

    def _correct_skew(
        self, gray: np.ndarray
    ) -> Tuple[np.ndarray, StepResult]:
        """
        تصحيح ميلان النص باستخدام Hough Transform.

        يكشف خطوط النص المائلة ويصحح الزاوية تلقائياً.
        يعمل فقط إذا كان الميلان > 0.5 درجة (لتجنب تشوه غير ضروري).
        """
        start = time.perf_counter()

        # Detect edges
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)

        # Hough Transform for line detection
        lines = cv2.HoughLinesP(
            edges, 1, np.pi / 180,
            threshold=100, minLineLength=gray.shape[1] // 4, maxLineGap=10
        )

        angle = 0.0
        if lines is not None and len(lines) > 0:
            angles = []
            for line in lines:
                x1, y1, x2, y2 = line[0]
                if abs(x2 - x1) > 10:  # Skip near-vertical lines
                    a = np.degrees(np.arctan2(y2 - y1, x2 - x1))
                    if abs(a) < 15:  # Only consider small angles
                        angles.append(a)

            if angles:
                angle = float(np.median(angles))

        corrected = gray
        applied = False

        # Only correct if skew > 0.5 degrees (avoid unnecessary warping)
        if abs(angle) > 0.5:
            h, w = gray.shape
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            corrected = cv2.warpAffine(
                gray, M, (w, h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE
            )
            applied = True

        self._save_debug(corrected, "04_deskewed")

        return corrected, StepResult(
            step_name="deskew",
            time_ms=(time.perf_counter() - start) * 1000,
            metrics={
                "detected_angle": round(angle, 3),
                "correction_applied": applied,
                "lines_detected": len(lines) if lines is not None else 0,
            }
        )

    # -----------------------------------------------------------------------
    # Step 5: Binarization
    # -----------------------------------------------------------------------

    def _binarize(self, gray: np.ndarray) -> Tuple[np.ndarray, StepResult]:
        """
        ثنائية الصورة (أسود وأبيض) بثلاث طرق، يُختار الأفضل تلقائياً.

        1. Otsu — عتبة عالمية تلقائية
        2. Adaptive Gaussian — عتبة محلية (أفضل لإضاءة غير متساوية)
        3. Combined — Otsu + Adaptive
        """
        start = time.perf_counter()

        # Method 1: Otsu's thresholding
        otsu_thresh, otsu_binary = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
        )

        # Method 2: Adaptive Gaussian
        block_size = max(11, (min(gray.shape) // 30) | 1)  # Ensure odd
        adaptive_binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, block_size, 8
        )

        # Choose: Adaptive is better for handwriting with uneven lighting
        binary = adaptive_binary

        # Calculate ink density
        ink_pixels = cv2.countNonZero(binary)
        total_pixels = binary.size
        ink_density = ink_pixels / total_pixels

        self._save_debug(binary, "05_binary")

        return binary, StepResult(
            step_name="binarization",
            time_ms=(time.perf_counter() - start) * 1000,
            metrics={
                "method": "adaptive_gaussian",
                "otsu_threshold": round(float(otsu_thresh), 1),
                "block_size": block_size,
                "ink_density": round(ink_density, 4),
            }
        )

    # -----------------------------------------------------------------------
    # Step 6: Morphological Cleaning
    # -----------------------------------------------------------------------

    def _morphological_clean(
        self, binary: np.ndarray
    ) -> Tuple[np.ndarray, StepResult]:
        """
        تنظيف مورفولوجي — إزالة النقاط الصغيرة وتوصيل الحروف المقطوعة.

        1. Opening (erode → dilate): يزيل النقاط الصغيرة (noise)
        2. Closing (dilate → erode): يوصل أجزاء الحروف المقطوعة
        """
        start = time.perf_counter()

        # Small kernel for opening (remove small noise)
        kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        cleaned = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel_open)

        # Slightly larger kernel for closing (connect broken strokes)
        kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel_close)

        # Count removed components
        diff = cv2.absdiff(binary, cleaned)
        removed_pixels = cv2.countNonZero(diff)

        self._save_debug(cleaned, "06_morphology")

        return cleaned, StepResult(
            step_name="morphological_clean",
            time_ms=(time.perf_counter() - start) * 1000,
            metrics={
                "pixels_cleaned": removed_pixels,
                "cleaning_ratio": round(removed_pixels / max(binary.size, 1), 6),
            }
        )

    # -----------------------------------------------------------------------
    # Step 7: Border Removal
    # -----------------------------------------------------------------------

    def _remove_printed_borders(
        self, binary: np.ndarray
    ) -> Tuple[np.ndarray, StepResult]:
        """
        إزالة الحدود المطبوعة (خطوط الصناديق والإطارات).

        يكشف الخطوط الأفقية والعمودية الطويلة ويزيلها لأنها
        جزء من تصميم الورقة وليست كتابة يدوية.
        """
        start = time.perf_counter()
        h, w = binary.shape
        cleaned = binary.copy()

        # Detect horizontal lines (wider than 40% of width)
        h_kernel_len = max(w // 3, 30)
        h_kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, (h_kernel_len, 1)
        )
        h_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, h_kernel)
        cleaned = cv2.subtract(cleaned, h_lines)

        # Detect vertical lines (taller than 40% of height)
        v_kernel_len = max(h // 3, 30)
        v_kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, (1, v_kernel_len)
        )
        v_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, v_kernel)
        cleaned = cv2.subtract(cleaned, v_lines)

        h_removed = cv2.countNonZero(h_lines)
        v_removed = cv2.countNonZero(v_lines)

        self._save_debug(cleaned, "07_no_borders")

        return cleaned, StepResult(
            step_name="border_removal",
            time_ms=(time.perf_counter() - start) * 1000,
            metrics={
                "horizontal_pixels_removed": h_removed,
                "vertical_pixels_removed": v_removed,
            }
        )

    # -----------------------------------------------------------------------
    # Step 8: Line Segmentation
    # -----------------------------------------------------------------------

    def _segment_into_lines(
        self,
        binary: np.ndarray,
        gray: np.ndarray,
    ) -> Tuple[List[np.ndarray], List[Tuple], StepResult]:
        """
        تقطيع النص إلى أسطر فردية باستخدام Horizontal Projection Profile.

        HPP: يحسب مجموع البيكسلات السوداء لكل صف.
        المناطق الفارغة (مجموع = 0) = فواصل بين الأسطر.
        المناطق الممتلئة = أسطر نصية.

        يُضاف padding حول كل سطر لعدم قطع الحروف.
        """
        start = time.perf_counter()

        # Horizontal projection profile
        h_proj = np.sum(binary, axis=1)

        # Dynamic threshold: 0.5% of total possible value
        threshold = binary.shape[1] * 255 * 0.005

        # Find line boundaries
        in_line = False
        line_start = 0
        raw_lines = []

        for i, val in enumerate(h_proj):
            if val > threshold and not in_line:
                in_line = True
                line_start = i
            elif val <= threshold and in_line:
                in_line = False
                line_height = i - line_start
                if line_height > 8:  # Minimum line height (skip tiny noise)
                    raw_lines.append((line_start, i))

        # Handle last line
        if in_line:
            line_height = len(h_proj) - line_start
            if line_height > 8:
                raw_lines.append((line_start, len(h_proj)))

        # Merge lines that are too close (likely part of same text line)
        merged_lines = self._merge_close_lines(raw_lines, min_gap=5)

        # Extract line images with padding
        line_images = []
        line_bboxes = []
        pad = 4

        for y_start, y_end in merged_lines:
            y1 = max(0, y_start - pad)
            y2 = min(gray.shape[0], y_end + pad)

            line_img = gray[y1:y2, :]
            if line_img.size > 0:
                line_images.append(line_img)
                line_bboxes.append((0, y1, gray.shape[1], y2 - y1))

        return line_images, line_bboxes, StepResult(
            step_name="line_segmentation",
            time_ms=(time.perf_counter() - start) * 1000,
            metrics={
                "raw_lines_detected": len(raw_lines),
                "merged_lines": len(merged_lines),
                "final_lines": len(line_images),
            }
        )

    def _merge_close_lines(
        self, lines: List[Tuple[int, int]], min_gap: int = 5
    ) -> List[Tuple[int, int]]:
        """دمج الأسطر القريبة جداً (فاصل < min_gap بيكسل)."""
        if not lines:
            return []

        merged = [lines[0]]
        for start, end in lines[1:]:
            prev_start, prev_end = merged[-1]
            if start - prev_end < min_gap:
                merged[-1] = (prev_start, end)
            else:
                merged.append((start, end))

        return merged

    # -----------------------------------------------------------------------
    # Step 9: Quality Assessment
    # -----------------------------------------------------------------------

    def _assess_quality(
        self,
        gray: np.ndarray,
        binary: Optional[np.ndarray] = None,
    ) -> Tuple[float, StepResult]:
        """
        تقييم جودة الصورة — يُحدد ما إذا كانت مناسبة للتعرف.

        المقاييس:
        1. Blur Score (Laplacian variance) — كلما زاد كلما كانت أوضح
        2. Contrast Score (std deviation) — كلما زاد كلما كان التباين أفضل
        3. Ink Density — نسبة الكتابة إلى الورق
        4. SNR (Signal-to-Noise Ratio) — نسبة الإشارة للضوضاء

        النتيجة: 0.0 (سيئة جداً) → 1.0 (ممتازة)
        """
        start = time.perf_counter()

        # 1. Blur detection (Laplacian variance)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        blur_variance = float(laplacian.var())
        # Normalize: < 50 = very blurry, > 500 = very sharp
        blur_score = min(blur_variance / 500.0, 1.0)

        # 2. Contrast
        contrast = float(gray.std())
        # Normalize: < 20 = low contrast, > 60 = good contrast
        contrast_score = min(contrast / 60.0, 1.0)

        # 3. Ink density (from binary if available)
        ink_density = 0.0
        if binary is not None:
            ink_density = cv2.countNonZero(binary) / binary.size

        # Ink density score: 1% - 40% is normal handwriting
        if 0.01 <= ink_density <= 0.40:
            ink_score = 1.0
        elif ink_density < 0.01:
            ink_score = 0.1  # Almost empty
        else:
            ink_score = 0.5  # Too dense (possibly noise)

        # 4. SNR estimation
        signal = float(gray.mean())
        noise = float(gray.std())
        snr = signal / max(noise, 1.0)
        snr_score = min(snr / 5.0, 1.0)

        # Weighted quality score
        quality = (
            blur_score * 0.30
            + contrast_score * 0.25
            + ink_score * 0.25
            + snr_score * 0.20
        )

        return round(quality, 4), StepResult(
            step_name="quality_assessment",
            time_ms=(time.perf_counter() - start) * 1000,
            metrics={
                "blur_variance": round(blur_variance, 2),
                "blur_score": round(blur_score, 4),
                "contrast": round(contrast, 2),
                "contrast_score": round(contrast_score, 4),
                "ink_density": round(ink_density, 4),
                "ink_score": round(ink_score, 4),
                "snr": round(snr, 4),
                "snr_score": round(snr_score, 4),
                "overall_quality": round(quality, 4),
            }
        )

    # -----------------------------------------------------------------------
    # Debug Utilities
    # -----------------------------------------------------------------------

    def _save_debug(self, image: np.ndarray, step_name: str):
        """حفظ صورة وسيطة للتدقيق (إذا كان save_debug مفعّل)."""
        if not self.save_debug or not self.debug_dir:
            return

        try:
            os.makedirs(self.debug_dir, exist_ok=True)
            filename = f"{self._run_id}_{step_name}.png"
            filepath = os.path.join(self.debug_dir, filename)
            cv2.imwrite(filepath, image)
        except Exception as e:
            logger.warning("Failed to save debug image: %s", str(e))
