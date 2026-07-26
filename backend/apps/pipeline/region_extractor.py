"""
Region Extractor — القص المركزي لمناطق الإجابة.

كان القص مدفوناً داخل qwen_vl_engine.py (God Class).
الآن أصبح مكوّن مستقل يعمل بشكل مركزي في الـ Pipeline.

المسؤولية الوحيدة (SRP):
  - استلام الصورة المستقيمة (aligned image)
  - استلام قائمة المناطق (من Layout + Dynamic ROI)
  - قص كل منطقة → إرجاع numpy arrays

لا يفعل أي شيء آخر:
  ❌ لا يكشف فارغ (Content Classifier)
  ❌ لا يحلل المحتوى (Modality Router)
  ❌ لا يعالج الصورة (Preprocessing)
  ❌ لا يستخرج نص (HTR)

Data Flow:
  Orchestrator
    ↓ aligned image + regions
  RegionExtractor
    ↓ cropped numpy arrays
  Orchestrator
    ↓ passes to Content Classifier → HTR
"""

import logging
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger("apps.pipeline.region_extractor")

MM_TO_INCH = 25.4


class RegionExtractor:
    """
    يقص مناطق الإجابة من الصورة المستقيمة.

    يدعم:
      - إحداثيات بالبيكسل (x, y, width, height)
      - إحداثيات بالميليمتر (dx_mm, dy_mm, width_mm, height_mm) مع DPI
      - حماية من القص خارج حدود الصورة
      - تسجيل دقيق لكل عملية قص
    """

    @staticmethod
    def mm_to_px(mm: float, dpi: int) -> int:
        """تحويل ميليمتر إلى بيكسل."""
        return int(mm * (dpi / MM_TO_INCH))

    @staticmethod
    def extract_regions(
        image: np.ndarray,
        regions: List[dict],
        dpi: int = 300,
    ) -> List[dict]:
        """
        قص مناطق متعددة من الصورة.

        Args:
            image: الصورة المستقيمة (BGR numpy array)
            regions: قائمة المناطق من القالب أو Dynamic ROI
                [{"question_id": 1, "region": {"x": 50, "y": 200, ...}}, ...]
            dpi: دقة المسح (لتحويل mm → px)

        Returns:
            قائمة بنفس الترتيب:
            [{"question_id": 1, "image": np.ndarray, "bbox": (x,y,w,h), ...}, ...]
        """
        if image is None or image.size == 0:
            logger.error("RegionExtractor: empty image")
            return []

        img_h, img_w = image.shape[:2]
        extracted = []

        for region_data in regions:
            q_id = region_data.get("question_id", 0)
            region = region_data.get("region", region_data)

            # Parse coordinates (mm or px)
            bbox = RegionExtractor._parse_bbox(region, dpi)
            if bbox is None:
                logger.warning(
                    "Region Q%d: invalid coordinates, skipping", q_id
                )
                extracted.append({
                    "question_id": q_id,
                    "image": None,
                    "bbox": (0, 0, 0, 0),
                    "status": "invalid_coordinates",
                })
                continue

            x, y, w, h = bbox

            # Clamp to image bounds
            x = max(0, min(x, img_w - 1))
            y = max(0, min(y, img_h - 1))
            w = min(w, img_w - x)
            h = min(h, img_h - y)

            if w <= 0 or h <= 0:
                logger.warning(
                    "Region Q%d: zero-size after clamping (x=%d,y=%d,w=%d,h=%d)",
                    q_id, x, y, w, h,
                )
                extracted.append({
                    "question_id": q_id,
                    "image": None,
                    "bbox": (x, y, w, h),
                    "status": "zero_size",
                })
                continue

            # Crop
            cropped = image[y:y + h, x:x + w].copy()

            extracted.append({
                "question_id": q_id,
                "image": cropped,
                "bbox": (x, y, w, h),
                "status": "ok",
            })

            logger.debug(
                "Region Q%s: cropped (%d,%d,%d,%d) → %dx%d",
                q_id, x, y, w, h, cropped.shape[1], cropped.shape[0],
            )

        logger.info(
            "RegionExtractor: %d regions processed, %d valid",
            len(regions),
            sum(1 for r in extracted if r["status"] == "ok"),
        )

        return extracted

    @staticmethod
    def _parse_bbox(
        region: dict, dpi: int
    ) -> Optional[Tuple[int, int, int, int]]:
        """
        تحليل إحداثيات المنطقة — يدعم mm و px.

        Returns: (x, y, w, h) بالبيكسل، أو None إذا غير صالحة.
        """
        # Try mm-based coordinates first
        if "dx_mm" in region:
            try:
                x = RegionExtractor.mm_to_px(float(region["dx_mm"]), dpi)
                y = RegionExtractor.mm_to_px(float(region["dy_mm"]), dpi)
                w = RegionExtractor.mm_to_px(float(region["width_mm"]), dpi)
                h = RegionExtractor.mm_to_px(float(region["height_mm"]), dpi)
                return (x, y, w, h)
            except (ValueError, KeyError):
                return None

        # Try pixel-based coordinates
        try:
            x = int(region.get("x", 0))
            y = int(region.get("y", 0))
            w = int(region.get("width", region.get("w", 0)))
            h = int(region.get("height", region.get("h", 0)))
            if w > 0 and h > 0:
                return (x, y, w, h)
            return None
        except (ValueError, TypeError):
            return None
