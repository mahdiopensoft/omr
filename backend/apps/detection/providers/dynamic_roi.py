"""
Dynamic ROI Expansion — التوسع الذكي لمنطقة الإجابة.

المشكلة:
  القالب يحدد مربعات إجابة بإحداثيات ثابتة (مثلاً x=50, y=200, w=500, h=150).
  لكن الطالب قد:
    - يكتب خارج المربع
    - يكمل في الهامش
    - يزحم سطرين في مساحة سطر واحد

  إذا قصصنا بالإحداثيات الجامدة ← نقص نصف الإجابة ← يُرسب الطالب ظلماً.

الحل الهندسي:
  1. نقص المربع بإحداثيات القالب كـ "نقطة انطلاق" (Seed Region)
  2. نوسّع المربع بهوامش أمان (Margin)
  3. نمرر المنطقة الموسّعة على كاشف حبر (Ink Tracker)
  4. إذا وُجد حبر خارج المربع الأصلي ← نوسّع لتغطيته
  5. نُرجع المربع النهائي الموسّع

Architecture:
  ┌────────────────────────────────────┐
  │      Template ROI (Seed)           │
  │  ┌──────────────────────────────┐  │
  │  │    Original answer box       │  │
  │  │    (from template coords)    │  │
  │  └──────────────────────────────┘  │
  │                                    │
  │  ← Margin expansion zone →         │
  │                                    │
  │  Ink detection scans this zone:    │
  │  - Found ink below? → expand ↓     │
  │  - Found ink right? → expand →     │
  │  - Found ink left?  → expand ←     │
  └────────────────────────────────────┘

References:
  - Invizo-OCR: template-based ROI + DBNet tracking
  - AHR-OCR2024: adaptive region detection
"""

import logging
import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import cv2
import numpy as np

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.detection.dynamic_roi")


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ROIRegion:
    """منطقة إجابة واحدة (قبل وبعد التوسع)."""

    question_id: int
    # Original template coordinates
    original_bbox: Tuple[int, int, int, int]  # (x, y, w, h)
    # Expanded coordinates (after ink tracking)
    expanded_bbox: Tuple[int, int, int, int] = (0, 0, 0, 0)
    # How much was expanded per direction (pixels)
    expansion: dict = field(default_factory=lambda: {
        "top": 0, "bottom": 0, "left": 0, "right": 0,
    })
    # Was expansion needed?
    was_expanded: bool = False
    # Confidence that expansion captured all ink
    coverage_confidence: float = 1.0
    # The cropped image
    image: Optional[np.ndarray] = None

    def to_dict(self) -> dict:
        return {
            "question_id": self.question_id,
            "original_bbox": self.original_bbox,
            "expanded_bbox": self.expanded_bbox,
            "expansion": self.expansion,
            "was_expanded": self.was_expanded,
            "coverage_confidence": round(self.coverage_confidence, 4),
        }


# ---------------------------------------------------------------------------
# Dynamic ROI Engine
# ---------------------------------------------------------------------------

class DynamicROIEngine(BaseEngine):
    """
    محرك التوسع الذكي لمناطق الإجابة.

    يأخذ صورة مستقيمة (aligned) + إحداثيات القالب،
    ويوسّع مربعات الإجابة تلقائياً لتشمل أي كتابة خارج المربع.

    Parameters:
        scan_margin_px: هامش المسح الأولي بالبيكسل (يبحث عن حبر ضمنه)
        expansion_step_px: خطوة التوسع (كم بيكسل يوسّع كل مرة)
        max_expansion_px: أقصى توسع مسموح (يمنع التوسع اللانهائي)
        ink_threshold: الحد الأدنى لكثافة الحبر لاعتبار المنطقة فيها كتابة
        min_ink_pixels: الحد الأدنى لعدد بيكسلات الحبر لاعتبار المنطقة غير فارغة
    """

    def __init__(
        self,
        scan_margin_px: int = 60,
        expansion_step_px: int = 20,
        max_expansion_px: int = 200,
        ink_threshold: float = 0.005,
        min_ink_pixels: int = 50,
    ):
        self._scan_margin = scan_margin_px
        self._expansion_step = expansion_step_px
        self._max_expansion = max_expansion_px
        self._ink_threshold = ink_threshold
        self._min_ink_pixels = min_ink_pixels
        super().__init__()

    @property
    def engine_name(self) -> str:
        return "dynamic_roi"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        توسيع مناطق الإجابة ديناميكياً.

        Args:
            input_data: {
                "image": np.ndarray (الصورة المستقيمة بالكامل),
                "regions": [
                    {"question_id": 1, "x": 50, "y": 200, "w": 500, "h": 150},
                    {"question_id": 2, "x": 50, "y": 400, "w": 500, "h": 200},
                ]
            }

        Returns:
            EngineResult with expanded regions and cropped images.
        """
        start_time = time.perf_counter()

        image = input_data.get("image")
        regions = input_data.get("regions", [])

        if image is None:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=["No image provided"],
            )

        if not regions:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=["No regions provided"],
            )

        img_h, img_w = image.shape[:2]

        # Prepare binary image for ink detection (once for all regions)
        binary = self._prepare_binary(image)

        expanded_regions = []
        total_expanded = 0

        for region_data in regions:
            q_id = region_data.get("question_id", 0)
            x = region_data.get("x", 0)
            y = region_data.get("y", 0)
            w = region_data.get("w", 0)
            h = region_data.get("h", 0)

            roi = ROIRegion(
                question_id=q_id,
                original_bbox=(x, y, w, h),
            )

            # Expand the ROI
            expanded = self._expand_roi(
                binary, x, y, w, h, img_w, img_h
            )

            ex, ey, ew, eh = expanded
            roi.expanded_bbox = expanded

            # Calculate expansion per direction
            roi.expansion = {
                "top": max(0, y - ey),
                "bottom": max(0, (ey + eh) - (y + h)),
                "left": max(0, x - ex),
                "right": max(0, (ex + ew) - (x + w)),
            }

            roi.was_expanded = any(v > 0 for v in roi.expansion.values())
            if roi.was_expanded:
                total_expanded += 1

            # Crop the expanded region from original image
            roi.image = image[ey:ey + eh, ex:ex + ew].copy()

            # Calculate coverage confidence
            roi.coverage_confidence = self._calculate_coverage(
                binary, ex, ey, ew, eh, img_w, img_h
            )

            expanded_regions.append(roi)

        elapsed = (time.perf_counter() - start_time) * 1000

        logger.info(
            "DynamicROI: %d regions processed, %d expanded | time=%.1fms",
            len(regions), total_expanded, elapsed,
        )

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=sum(r.coverage_confidence for r in expanded_regions)
            / max(len(expanded_regions), 1),
            data={
                "regions": [r.to_dict() for r in expanded_regions],
                "total_regions": len(regions),
                "total_expanded": total_expanded,
                "expansion_rate": round(total_expanded / max(len(regions), 1), 4),
            },
            provider_used="ink_tracking",
            metadata={
                "scan_margin_px": self._scan_margin,
                "max_expansion_px": self._max_expansion,
                "ink_threshold": self._ink_threshold,
            },
        )

    # ------------------------------------------------------------------
    # Binary preparation
    # ------------------------------------------------------------------

    def _prepare_binary(self, image: np.ndarray) -> np.ndarray:
        """
        تحضير صورة ثنائية لكشف الحبر.

        يستخدم Adaptive Threshold لأنه أفضل مع:
        - إضاءة غير متساوية (من الماسح الضوئي)
        - ظل يد الطالب
        - ورق ملوّن/رمادي
        """
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        # CLAHE to normalize illumination
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray = clahe.apply(gray)

        # Adaptive threshold (handles uneven lighting)
        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 25, 12
        )

        # Small morphological opening to remove noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)

        return binary

    # ------------------------------------------------------------------
    # Core expansion logic
    # ------------------------------------------------------------------

    def _expand_roi(
        self,
        binary: np.ndarray,
        x: int, y: int, w: int, h: int,
        img_w: int, img_h: int,
    ) -> Tuple[int, int, int, int]:
        """
        توسيع مربع الإجابة ديناميكياً بتتبع الحبر.

        Algorithm:
          1. نبدأ بالمربع الأصلي (Seed)
          2. نفحص شرائح (strips) خارج كل حافة
          3. إذا وجدنا حبر في شريحة ← نوسّع في ذلك الاتجاه
          4. نكرر حتى لا نجد حبراً أو نصل الحد الأقصى

        Returns:
            (x, y, w, h) — الإحداثيات الموسّعة
        """
        # Initialize with original bounds
        curr_x1 = x
        curr_y1 = y
        curr_x2 = x + w
        curr_y2 = y + h

        # Expand in each direction independently
        for direction in ("bottom", "top", "right", "left"):
            expanded_so_far = 0

            while expanded_so_far < self._max_expansion:
                # Define the strip to scan
                strip = self._get_scan_strip(
                    binary,
                    curr_x1, curr_y1, curr_x2, curr_y2,
                    direction, self._expansion_step,
                    img_w, img_h,
                )

                if strip is None or strip.size == 0:
                    break

                # Check if there's ink in this strip
                ink_pixels = cv2.countNonZero(strip)
                ink_density = ink_pixels / max(strip.size, 1)

                if ink_pixels < self._min_ink_pixels and ink_density < self._ink_threshold:
                    break  # No ink found → stop expanding

                # Expand
                if direction == "bottom":
                    curr_y2 = min(curr_y2 + self._expansion_step, img_h)
                elif direction == "top":
                    curr_y1 = max(curr_y1 - self._expansion_step, 0)
                elif direction == "right":
                    curr_x2 = min(curr_x2 + self._expansion_step, img_w)
                elif direction == "left":
                    curr_x1 = max(curr_x1 - self._expansion_step, 0)

                expanded_so_far += self._expansion_step

                logger.debug(
                    "ROI expanded %s by %dpx (ink=%d, density=%.4f)",
                    direction, self._expansion_step, ink_pixels, ink_density,
                )

        # Add safety margin (catch partially-detected strokes at the edge)
        safety = 5
        curr_x1 = max(curr_x1 - safety, 0)
        curr_y1 = max(curr_y1 - safety, 0)
        curr_x2 = min(curr_x2 + safety, img_w)
        curr_y2 = min(curr_y2 + safety, img_h)

        return (curr_x1, curr_y1, curr_x2 - curr_x1, curr_y2 - curr_y1)

    def _get_scan_strip(
        self,
        binary: np.ndarray,
        x1: int, y1: int, x2: int, y2: int,
        direction: str,
        step: int,
        img_w: int, img_h: int,
    ) -> Optional[np.ndarray]:
        """
        استخراج شريحة (Strip) خارج حافة المربع الحالي.

        الشريحة هي منطقة ضيقة (بعرض step بيكسل) ملاصقة للحافة.
        نفحصها للبحث عن حبر.

              ┌─────────────────────┐
              │    Current ROI      │
              │                     │
              └─────────────────────┘
              ▼▼▼▼▼▼▼▼▼▼▼▼▼▼▼▼▼▼▼▼▼  ← bottom strip (step px height)
        """
        if direction == "bottom":
            sy1 = y2
            sy2 = min(y2 + step, img_h)
            sx1, sx2 = x1, x2
        elif direction == "top":
            sy1 = max(y1 - step, 0)
            sy2 = y1
            sx1, sx2 = x1, x2
        elif direction == "right":
            sx1 = x2
            sx2 = min(x2 + step, img_w)
            sy1, sy2 = y1, y2
        elif direction == "left":
            sx1 = max(x1 - step, 0)
            sx2 = x1
            sy1, sy2 = y1, y2
        else:
            return None

        if sy1 >= sy2 or sx1 >= sx2:
            return None

        return binary[sy1:sy2, sx1:sx2]

    # ------------------------------------------------------------------
    # Coverage confidence
    # ------------------------------------------------------------------

    def _calculate_coverage(
        self,
        binary: np.ndarray,
        x: int, y: int, w: int, h: int,
        img_w: int, img_h: int,
    ) -> float:
        """
        حساب ثقة التغطية — هل التوسع شمل كل الحبر؟

        يفحص شريحة رفيعة خارج المربع الموسّع:
        - إذا لا يوجد حبر خارجه ← ثقة عالية (1.0)
        - إذا يوجد حبر خارجه ← ثقة منخفضة (يحتاج توسع أكثر)
        """
        check_margin = 15  # بيكسل للفحص خارج المربع الموسّع
        ink_found_outside = 0
        checks = 0

        for direction in ("bottom", "top", "right", "left"):
            strip = self._get_scan_strip(
                binary,
                x, y, x + w, y + h,
                direction, check_margin,
                img_w, img_h,
            )

            if strip is not None and strip.size > 0:
                checks += 1
                ink = cv2.countNonZero(strip)
                density = ink / strip.size

                if density > self._ink_threshold:
                    ink_found_outside += 1

        if checks == 0:
            return 1.0

        # More ink outside = lower confidence
        return round(1.0 - (ink_found_outside / checks) * 0.5, 4)
