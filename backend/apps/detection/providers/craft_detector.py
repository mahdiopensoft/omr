"""
Hybrid Text Detection Engine — محرك كشف نص هجين بثلاث شبكات عصبية.

يدعم 3 backends قابلة للتبديل والاختبار:

  ┌──────────────────────────────────────────────────────┐
  │              TextDetectorEngine (Hybrid)              │
  │                                                      │
  │  Backend 1: CRAFT (VGG16)                           │
  │    - Character Region Awareness For Text             │
  │    - من مشروع AHR-OCR2024                           │
  │    - ممتاز للنص الإنجليزي والمطبوع                  │
  │                                                      │
  │  Backend 2: DBNet (ResNet) ⭐ الافتراضي             │
  │    - Differentiable Binarization Network             │
  │    - من مشروع Invizo-OCR                            │
  │    - أفضل للخط العربي المتصل (Cursive)              │
  │    - يفصل الكلمات المتصلة بشكل أدق                 │
  │    - عبر PaddleOCR                                   │
  │                                                      │
  │  Backend 3: OpenCV (Fallback)                        │
  │    - Morphology + Contours                           │
  │    - لا يحتاج GPU                                   │
  │    - أقل دقة لكن يعمل دائماً                       │
  └──────────────────────────────────────────────────────┘

Usage:
  # Default: DBNet (best for Arabic)
  engine = TextDetectorEngine()

  # Switch to CRAFT
  engine = TextDetectorEngine(backend="craft")

  # Force OpenCV fallback
  engine = TextDetectorEngine(backend="opencv")

References:
  - CRAFT: https://arxiv.org/abs/1904.01941
  - DBNet: https://arxiv.org/abs/1911.08947
  - Invizo-OCR: DBNet for Arabic handwritten text detection
  - AHR-OCR2024: CRAFT for Arabic text segmentation
"""

import logging
import os
import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import cv2
import numpy as np

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.detection")


# ------------------------------------------------------------------
# Data Classes
# ------------------------------------------------------------------

@dataclass
class TextRegion:
    """Detected text region with metadata."""
    bbox: Tuple[int, int, int, int]  # (x_min, y_min, x_max, y_max)
    confidence: float
    text_type: str  # "word", "line", "paragraph"
    polygon: Optional[np.ndarray] = None
    area: int = 0
    aspect_ratio: float = 0.0

    def to_dict(self) -> dict:
        return {
            "bbox": list(self.bbox),
            "confidence": round(self.confidence, 4),
            "text_type": self.text_type,
            "area": self.area,
            "aspect_ratio": round(self.aspect_ratio, 4),
        }


@dataclass
class DetectionResult:
    """Full detection output."""
    regions: List[TextRegion] = field(default_factory=list)
    line_regions: List[TextRegion] = field(default_factory=list)
    word_regions: List[TextRegion] = field(default_factory=list)
    detection_time_ms: float = 0.0
    method: str = "dbnet"
    image_size: Tuple[int, int] = (0, 0)


# ------------------------------------------------------------------
# Hybrid Text Detection Engine
# ------------------------------------------------------------------

class CRAFTDetectorEngine(BaseEngine):
    """
    Hybrid text detection with switchable neural network backends.

    Supports:
      - "dbnet"  : DBNet via PaddleOCR (best for Arabic cursive) ⭐ DEFAULT
      - "craft"  : CRAFT via craft-text-detector (good for English/printed)
      - "opencv" : OpenCV contour fallback (no GPU needed)

    The backend can be switched at initialization or runtime via provider
    registration. All backends output the same TextRegion format.
    """

    # Supported backends in priority order
    BACKENDS = ("dbnet", "craft", "opencv")

    def __init__(self, **kwargs):
        # Backend selection: dbnet (default), craft, or opencv
        self._preferred_backend = kwargs.get("backend", "dbnet")

        # CRAFT settings
        self._text_threshold = kwargs.get("text_threshold", 0.7)
        self._link_threshold = kwargs.get("link_threshold", 0.4)
        self._low_text_threshold = kwargs.get("low_text", 0.4)

        # DBNet settings (PaddleOCR)
        self._det_db_thresh = kwargs.get("det_db_thresh", 0.3)
        self._det_db_box_thresh = kwargs.get("det_db_box_thresh", 0.5)

        # Common settings
        self._long_size = kwargs.get("long_size", 1280)
        self._use_cuda = kwargs.get("cuda", True)
        self._line_merge_y_threshold = kwargs.get("line_merge_y", 20)
        self._min_region_area = kwargs.get("min_area", 100)

        # Lazy-loaded backends
        self._craft = None
        self._paddle_ocr = None
        self._active_backend = None

        # Remove backend from kwargs before passing to BaseEngine
        kwargs.pop("backend", None)
        super().__init__(**kwargs)

    @property
    def engine_name(self) -> str:
        return "text_detection"

    # ------------------------------------------------------------------
    # Backend Initialization
    # ------------------------------------------------------------------

    def _init_backend(self) -> str:
        """
        Initialize the preferred backend, with fallback chain.

        Priority: preferred → next available → opencv (always works)
        Returns the name of the active backend.
        """
        if self._active_backend is not None:
            return self._active_backend

        # Try preferred backend first
        if self._preferred_backend == "dbnet":
            if self._init_dbnet():
                return self._active_backend
            if self._init_craft():
                return self._active_backend

        elif self._preferred_backend == "craft":
            if self._init_craft():
                return self._active_backend
            if self._init_dbnet():
                return self._active_backend

        # Ultimate fallback: OpenCV (always available)
        self._active_backend = "opencv"
        logger.info("Using OpenCV fallback for text detection")
        return self._active_backend

    def _init_dbnet(self) -> bool:
        """
        Initialize DBNet via PaddleOCR.

        DBNet Architecture (from Invizo-OCR paper):
          ResNet backbone → FPN → Differentiable Binarization
          - Learns adaptive thresholds per pixel
          - Better at separating connected Arabic characters
          - Outputs word-level polygons with confidence scores
        """
        try:
            # Skip PaddleOCR's network connectivity check (blocks in offline env)
            os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

            from paddleocr import PaddleOCR

            logger.info("Loading DBNet text detector via PaddleOCR...")
            load_start = time.perf_counter()

            # PaddleOCR v3.3+ API
            self._paddle_ocr = PaddleOCR(
                lang="ar",
                use_doc_orientation_classify=False,
                use_doc_unwarping=False,
                use_textline_orientation=False,
                text_det_thresh=self._det_db_thresh,
                text_det_box_thresh=self._det_db_box_thresh,
            )

            load_time = (time.perf_counter() - load_start) * 1000
            logger.info("DBNet (PaddleOCR) loaded in %.1fms", load_time)
            self._active_backend = "dbnet"
            return True

        except ImportError:
            logger.warning("PaddleOCR not available. pip install paddleocr")
            return False
        except Exception as e:
            logger.warning("DBNet init failed: %s", e)
            return False

    def _init_craft(self) -> bool:
        """
        Initialize CRAFT text detector.

        CRAFT Architecture (from AHR-OCR2024):
          VGG16 backbone → Region Score Map → Affinity Score Map
          - Character-level detection
          - Groups characters into words via affinity
        """
        try:
            # Compatibility patch for torchvision >= 0.13
            try:
                from torchvision.models.vgg import model_urls  # noqa: F401
            except ImportError:
                import torchvision.models.vgg as _vgg_module
                _vgg_module.model_urls = {
                    "vgg16_bn": "https://download.pytorch.org/models/vgg16_bn-6c64b313.pth",
                }

            from craft_text_detector import Craft

            logger.info("Loading CRAFT text detector...")
            load_start = time.perf_counter()

            self._craft = Craft(
                output_dir=None,
                crop_type="poly",
                cuda=self._use_cuda and self._check_cuda(),
                text_threshold=self._text_threshold,
                link_threshold=self._link_threshold,
                low_text=self._low_text_threshold,
                long_size=self._long_size,
            )

            load_time = (time.perf_counter() - load_start) * 1000
            logger.info("CRAFT loaded in %.1fms", load_time)
            self._active_backend = "craft"
            return True

        except ImportError:
            logger.warning("CRAFT not available. pip install craft-text-detector")
            return False
        except Exception as e:
            logger.warning("CRAFT init failed: %s", e)
            return False

    @staticmethod
    def _check_cuda() -> bool:
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False

    # ------------------------------------------------------------------
    # Main Processing
    # ------------------------------------------------------------------

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Detect text regions in an image.

        Args:
            input_data: {"image_path": str} OR {"image": np.ndarray}
        """
        start_time = time.perf_counter()

        # Load image
        image = input_data.get("image")
        if image is None:
            image_path = input_data.get("image_path", "")
            if not os.path.exists(image_path):
                return EngineResult(
                    engine_name=self.engine_name,
                    status="error",
                    errors=[f"Image not found: {image_path}"],
                )
            image = cv2.imread(image_path)

        if image is None or image.size == 0:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=["Failed to load image"],
            )

        img_h, img_w = image.shape[:2]

        # Initialize and detect
        backend = self._init_backend()

        if backend == "dbnet":
            detection = self._detect_with_dbnet(image)
        elif backend == "craft":
            detection = self._detect_with_craft(image)
        else:
            detection = self._detect_with_opencv(image)

        detection.image_size = (img_w, img_h)
        detection.detection_time_ms = (time.perf_counter() - start_time) * 1000

        # Group word regions into lines
        if detection.word_regions:
            detection.line_regions = self._merge_into_lines(
                detection.word_regions, img_h
            )

        total_regions = len(detection.word_regions)
        total_lines = len(detection.line_regions)
        avg_conf = (
            sum(r.confidence for r in detection.word_regions) / total_regions
            if total_regions > 0 else 0.0
        )

        logger.info(
            "Detection: %d words → %d lines | backend=%s | time=%.1fms",
            total_regions, total_lines,
            detection.method, detection.detection_time_ms,
        )

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=round(avg_conf, 4),
            data={
                "word_regions": [r.to_dict() for r in detection.word_regions],
                "line_regions": [r.to_dict() for r in detection.line_regions],
                "total_words": total_regions,
                "total_lines": total_lines,
                "detection_method": detection.method,
                "detection_time_ms": round(detection.detection_time_ms, 2),
                "image_width": img_w,
                "image_height": img_h,
            },
            provider_used=detection.method,
        )

    # ------------------------------------------------------------------
    # Backend 1: DBNet (PaddleOCR) — Best for Arabic ⭐
    # ------------------------------------------------------------------

    def _detect_with_dbnet(self, image: np.ndarray) -> DetectionResult:
        """
        Detect text using DBNet via PaddleOCR v3.3.

        DBNet (Differentiable Binarization):
        1. ResNet50 backbone extracts features
        2. FPN (Feature Pyramid Network) for multi-scale detection
        3. Differentiable binarization learns per-pixel thresholds
        4. Post-processing extracts word polygons with confidence

        Why better for Arabic:
        - Learns binarization thresholds adaptively
        - Better at separating overlapping/connected characters
        - PaddleOCR's PP-OCRv5 model trained on multilingual data
        """
        result = DetectionResult(method="dbnet")

        try:
            # PaddleOCR v3.3: predict() → generator of OCRResult (dict subclass)
            predictions = self._paddle_ocr.predict(image)

            for ocr_result in predictions:
                # OCRResult is a dict subclass with keys:
                #   rec_polys: detection polygons (4-point np arrays)
                #   rec_scores: confidence scores per region
                #   rec_texts: recognized text per region (bonus)
                polys = ocr_result.get("rec_polys", ocr_result.get("dt_polys", []))
                scores = ocr_result.get("rec_scores", [])

                if not polys:
                    continue

                for i, polygon in enumerate(polys):
                    polygon = np.array(polygon, dtype=np.int32)
                    x_min = int(polygon[:, 0].min())
                    y_min = int(polygon[:, 1].min())
                    x_max = int(polygon[:, 0].max())
                    y_max = int(polygon[:, 1].max())

                    width = x_max - x_min
                    height = y_max - y_min
                    area = width * height

                    if area < self._min_region_area:
                        continue

                    conf = float(scores[i]) if i < len(scores) else 0.85

                    region = TextRegion(
                        bbox=(x_min, y_min, x_max, y_max),
                        confidence=conf,
                        text_type="word",
                        polygon=polygon,
                        area=area,
                        aspect_ratio=width / max(height, 1),
                    )
                    result.word_regions.append(region)

            # Sort: top-to-bottom, right-to-left (Arabic reading order)
            result.word_regions.sort(
                key=lambda r: (r.bbox[1], -r.bbox[0])
            )

        except Exception as e:
            logger.error("DBNet detection failed: %s — falling back to OpenCV", e)
            return self._detect_with_opencv(image)

        return result

    # ------------------------------------------------------------------
    # Backend 2: CRAFT
    # ------------------------------------------------------------------

    def _detect_with_craft(self, image: np.ndarray) -> DetectionResult:
        """
        Detect text using CRAFT neural network.

        CRAFT Architecture:
        1. VGG16 backbone extracts multi-scale features
        2. Region score: probability of each pixel being a character center
        3. Affinity score: probability of adjacency between characters
        4. Connected components → word-level boxes
        """
        result = DetectionResult(method="craft")

        try:
            prediction = self._craft.detect_text(image)
            boxes = prediction.get("boxes", [])

            for polygon in boxes:
                polygon = np.array(polygon, dtype=np.int32)
                x_min = int(polygon[:, 0].min())
                y_min = int(polygon[:, 1].min())
                x_max = int(polygon[:, 0].max())
                y_max = int(polygon[:, 1].max())

                width = x_max - x_min
                height = y_max - y_min
                area = width * height

                if area < self._min_region_area:
                    continue

                region = TextRegion(
                    bbox=(x_min, y_min, x_max, y_max),
                    confidence=0.9,
                    text_type="word",
                    polygon=polygon,
                    area=area,
                    aspect_ratio=width / max(height, 1),
                )
                result.word_regions.append(region)

            result.word_regions.sort(
                key=lambda r: (r.bbox[1], -r.bbox[0])
            )

        except Exception as e:
            logger.error("CRAFT failed: %s — falling back to OpenCV", e)
            return self._detect_with_opencv(image)

        return result

    # ------------------------------------------------------------------
    # Backend 3: OpenCV Fallback (Classical CV)
    # ------------------------------------------------------------------

    def _detect_with_opencv(self, image: np.ndarray) -> DetectionResult:
        """
        Fallback: morphology + contours. Not deep learning.
        """
        result = DetectionResult(method="opencv_fallback")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 31, 15
        )

        # Horizontal + vertical dilation to connect text components
        h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1))
        h_dilated = cv2.dilate(binary, h_kernel, iterations=2)
        v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 5))
        dilated = cv2.dilate(h_dilated, v_kernel, iterations=1)

        contours, _ = cv2.findContours(
            dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        img_area = image.shape[0] * image.shape[1]

        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            area = w * h

            if area < self._min_region_area or area > img_area * 0.9:
                continue
            if w < 10 or h < 5:
                continue

            region = TextRegion(
                bbox=(x, y, x + w, y + h),
                confidence=0.6,
                text_type="word",
                area=area,
                aspect_ratio=w / max(h, 1),
            )
            result.word_regions.append(region)

        result.word_regions.sort(key=lambda r: (r.bbox[1], -r.bbox[0]))
        return result

    # ------------------------------------------------------------------
    # Line Merging — Group words into lines
    # ------------------------------------------------------------------

    def _merge_into_lines(
        self, word_regions: List[TextRegion], img_height: int
    ) -> List[TextRegion]:
        """
        Group word-level detections into text lines.

        Uses dynamic y-threshold based on average word height.
        """
        if not word_regions:
            return []

        avg_height = np.mean([
            r.bbox[3] - r.bbox[1] for r in word_regions
        ])
        y_threshold = max(self._line_merge_y_threshold, avg_height * 0.6)

        sorted_regions = sorted(
            word_regions,
            key=lambda r: (r.bbox[1] + r.bbox[3]) / 2
        )

        lines: List[List[TextRegion]] = []
        current_line: List[TextRegion] = [sorted_regions[0]]
        current_y_center = (
            sorted_regions[0].bbox[1] + sorted_regions[0].bbox[3]
        ) / 2

        for region in sorted_regions[1:]:
            y_center = (region.bbox[1] + region.bbox[3]) / 2

            if abs(y_center - current_y_center) <= y_threshold:
                current_line.append(region)
                current_y_center = np.mean([
                    (r.bbox[1] + r.bbox[3]) / 2 for r in current_line
                ])
            else:
                lines.append(current_line)
                current_line = [region]
                current_y_center = y_center

        lines.append(current_line)

        line_regions = []
        for line_words in lines:
            x_min = min(r.bbox[0] for r in line_words)
            y_min = min(r.bbox[1] for r in line_words)
            x_max = max(r.bbox[2] for r in line_words)
            y_max = max(r.bbox[3] for r in line_words)

            avg_conf = float(np.mean([r.confidence for r in line_words]))

            line_regions.append(TextRegion(
                bbox=(x_min, y_min, x_max, y_max),
                confidence=avg_conf,
                text_type="line",
                area=(x_max - x_min) * (y_max - y_min),
                aspect_ratio=(x_max - x_min) / max(y_max - y_min, 1),
            ))

        return line_regions

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def cleanup(self):
        """Release model resources."""
        if self._craft is not None:
            try:
                self._craft.unload_craftnet_model()
                self._craft.unload_refinenet_model()
            except Exception:
                pass
            self._craft = None

        self._paddle_ocr = None
        self._active_backend = None
        logger.info("Text detection models unloaded")
