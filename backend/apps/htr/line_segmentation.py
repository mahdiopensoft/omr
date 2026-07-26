"""
Advanced Line Segmentation — تقطيع الأسطر بتحليل المكونات المتصلة.

المشكلة مع HPP (Horizontal Projection Profile):
  - يفشل عندما يزحم الطالب سطرين فوق بعض
  - لا يفرّق بين السطر المطبوع والحبر اليدوي
  - يعتمد على "فراغ أفقي كامل" بين الأسطر

الحل (Connected Component + Seam Analysis):
  1. نكشف كل المكونات المتصلة (حروف/كلمات)
  2. نجمّعها في أسطر بناءً على القرب العمودي (Y-clustering)
  3. إذا تداخلت مكونات من سطرين مختلفين ← نستخدم Seam Carving لفصلها
  4. لكل سطر: نحسب bounding box + confidence

Architecture:
  ┌─────────────────────────────────────────────┐
  │         Advanced Line Segmentation          │
  │                                             │
  │  [1] Binary → Connected Components          │
  │         ↓                                   │
  │  [2] Filter noise + sort by Y               │
  │         ↓                                   │
  │  [3] Y-Clustering (group into lines)        │
  │         ↓                                   │
  │  [4] Overlap detection (crowded lines)      │
  │         ↓                                   │
  │  [5] Seam separation (split overlaps)       │
  │         ↓                                   │
  │  [6] Final line images + bboxes             │
  └─────────────────────────────────────────────┘

References:
  - "Text Line Segmentation of Historical Documents" (Saabni et al.)
  - CRAFT + connected component grouping approach
  - Seam carving for overlapping line separation
"""

import logging
import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger("apps.htr.line_segmentation")


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class TextLine:
    """سطر نصي واحد مقطّع."""
    line_id: int
    bbox: Tuple[int, int, int, int]  # (x, y, w, h)
    image: Optional[np.ndarray] = None
    num_components: int = 0
    avg_component_height: float = 0.0
    confidence: float = 1.0
    is_overlapping: bool = False  # True if was separated from another line


@dataclass
class SegmentationResult:
    """نتيجة تقطيع الأسطر."""
    lines: List[TextLine] = field(default_factory=list)
    total_components: int = 0
    overlapping_pairs: int = 0
    processing_time_ms: float = 0.0

    def to_dict(self) -> dict:
        return {
            "lines_detected": len(self.lines),
            "total_components": self.total_components,
            "overlapping_pairs": self.overlapping_pairs,
            "processing_time_ms": round(self.processing_time_ms, 2),
            "lines": [
                {
                    "line_id": l.line_id,
                    "bbox": l.bbox,
                    "num_components": l.num_components,
                    "confidence": round(l.confidence, 4),
                    "is_overlapping": l.is_overlapping,
                }
                for l in self.lines
            ],
        }


# ---------------------------------------------------------------------------
# Advanced Line Segmenter
# ---------------------------------------------------------------------------

class AdvancedLineSegmenter:
    """
    مقطّع أسطر متقدم — يتعامل مع الأسطر المتزاحمة والمتداخلة.

    يستخدم Connected Component Analysis بدل HPP التقليدي.

    Parameters:
        min_component_area: أصغر مكوّن يُعتبر (بيكسل²)
        line_merge_threshold: إذا فاصل Y بين مكونين < هذا → نفس السطر
        overlap_iou_threshold: إذا IOU عمودي > هذا → أسطر متداخلة
        padding: هامش حول كل سطر (بيكسل)
    """

    def __init__(
        self,
        min_component_area: int = 15,
        line_merge_threshold: float = 0.6,
        overlap_iou_threshold: float = 0.3,
        padding: int = 5,
    ):
        self._min_area = min_component_area
        self._merge_th = line_merge_threshold
        self._overlap_th = overlap_iou_threshold
        self._padding = padding

    def segment(
        self,
        image: np.ndarray,
        binary: Optional[np.ndarray] = None,
    ) -> SegmentationResult:
        """
        تقطيع صورة إلى أسطر نصية.

        Args:
            image: صورة grayscale أو BGR
            binary: صورة ثنائية (اختياري — يُنشأ تلقائياً)

        Returns:
            SegmentationResult مع الأسطر والبيانات الوصفية
        """
        start = time.perf_counter()
        result = SegmentationResult()

        if image is None or image.size == 0:
            return result

        # Ensure grayscale
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        img_h, img_w = gray.shape

        # Prepare binary
        if binary is None:
            binary = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV, 25, 12
            )
            # Clean noise
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
            binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)

        # Step 1: Extract connected components
        components = self._extract_components(binary)
        result.total_components = len(components)

        if not components:
            result.processing_time_ms = (time.perf_counter() - start) * 1000
            return result

        # Step 2: Cluster components into lines
        line_groups = self._cluster_into_lines(components, img_h)

        # Step 3: Detect and resolve overlaps
        line_groups, overlap_count = self._resolve_overlaps(line_groups)
        result.overlapping_pairs = overlap_count

        # Step 4: Build final line images
        for idx, group in enumerate(line_groups):
            if not group:
                continue

            text_line = self._build_text_line(
                gray, group, idx, img_w, img_h
            )
            result.lines.append(text_line)

        # Sort lines top to bottom
        result.lines.sort(key=lambda l: l.bbox[1])

        # Re-number after sorting
        for idx, line in enumerate(result.lines):
            line.line_id = idx

        result.processing_time_ms = (time.perf_counter() - start) * 1000

        logger.info(
            "LineSegmentation: %d components → %d lines | overlaps=%d | time=%.1fms",
            result.total_components, len(result.lines),
            result.overlapping_pairs, result.processing_time_ms,
        )

        return result

    # ------------------------------------------------------------------
    # Step 1: Component extraction
    # ------------------------------------------------------------------

    def _extract_components(
        self, binary: np.ndarray
    ) -> List[dict]:
        """
        استخراج المكونات المتصلة مع معلوماتها.

        Returns:
            List of dicts: {x, y, w, h, area, cy, cx}
        """
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            binary, connectivity=8
        )

        components = []
        for i in range(1, num_labels):  # Skip background
            area = stats[i, cv2.CC_STAT_AREA]
            if area < self._min_area:
                continue

            x = stats[i, cv2.CC_STAT_LEFT]
            y = stats[i, cv2.CC_STAT_TOP]
            w = stats[i, cv2.CC_STAT_WIDTH]
            h = stats[i, cv2.CC_STAT_HEIGHT]

            components.append({
                "x": x, "y": y, "w": w, "h": h,
                "area": area,
                "cx": float(centroids[i, 0]),
                "cy": float(centroids[i, 1]),
            })

        # Sort by Y position (top to bottom), then X
        components.sort(key=lambda c: (c["cy"], c["cx"]))
        return components

    # ------------------------------------------------------------------
    # Step 2: Line clustering
    # ------------------------------------------------------------------

    def _cluster_into_lines(
        self, components: List[dict], img_h: int
    ) -> List[List[dict]]:
        """
        تجميع المكونات في أسطر بناءً على القرب العمودي.

        Algorithm (Bottom-Up Clustering):
          1. نحسب متوسط ارتفاع المكونات (median_h)
          2. مكوّنان في نفس السطر إذا:
             |cy1 - cy2| < median_h × merge_threshold
          3. نبني الأسطر بالتسلسل من أعلى لأسفل
        """
        if not components:
            return []

        # Estimate typical character height
        heights = [c["h"] for c in components]
        median_h = float(np.median(heights)) if heights else 20.0
        merge_distance = median_h * self._merge_th

        # Greedy line grouping
        lines: List[List[dict]] = []
        current_line: List[dict] = [components[0]]
        current_cy = components[0]["cy"]

        for comp in components[1:]:
            # Is this component on the same line?
            if abs(comp["cy"] - current_cy) <= merge_distance:
                current_line.append(comp)
                # Update running average of center Y
                current_cy = np.mean([c["cy"] for c in current_line])
            else:
                # New line
                lines.append(current_line)
                current_line = [comp]
                current_cy = comp["cy"]

        # Don't forget last line
        if current_line:
            lines.append(current_line)

        return lines

    # ------------------------------------------------------------------
    # Step 3: Overlap resolution
    # ------------------------------------------------------------------

    def _resolve_overlaps(
        self, line_groups: List[List[dict]]
    ) -> Tuple[List[List[dict]], int]:
        """
        كشف وحل التداخل بين الأسطر.

        إذا تداخل سطران عمودياً (IOU > threshold):
        - نحاول فصلهما بخط أفقي (Seam)
        - المكونات فوق الخط → السطر العلوي
        - المكونات تحت الخط → السطر السفلي
        """
        if len(line_groups) < 2:
            return line_groups, 0

        overlap_count = 0
        resolved = []
        skip_next = set()

        for i in range(len(line_groups)):
            if i in skip_next:
                continue

            if i + 1 < len(line_groups):
                bbox_i = self._group_bbox(line_groups[i])
                bbox_j = self._group_bbox(line_groups[i + 1])

                # Check vertical overlap
                y_overlap = self._vertical_overlap(bbox_i, bbox_j)

                if y_overlap > self._overlap_th:
                    # Merge and re-split
                    overlap_count += 1
                    merged = line_groups[i] + line_groups[i + 1]

                    split_y = self._find_split_seam(merged)

                    upper = [c for c in merged if c["cy"] <= split_y]
                    lower = [c for c in merged if c["cy"] > split_y]

                    if upper:
                        resolved.append(upper)
                    if lower:
                        resolved.append(lower)

                    skip_next.add(i + 1)

                    logger.debug(
                        "Resolved overlap at y=%.0f (upper=%d, lower=%d comps)",
                        split_y, len(upper), len(lower),
                    )
                    continue

            resolved.append(line_groups[i])

        return resolved, overlap_count

    def _group_bbox(
        self, group: List[dict]
    ) -> Tuple[int, int, int, int]:
        """حساب bounding box لمجموعة مكونات."""
        if not group:
            return (0, 0, 0, 0)

        x1 = min(c["x"] for c in group)
        y1 = min(c["y"] for c in group)
        x2 = max(c["x"] + c["w"] for c in group)
        y2 = max(c["y"] + c["h"] for c in group)

        return (x1, y1, x2 - x1, y2 - y1)

    def _vertical_overlap(
        self,
        bbox1: Tuple[int, int, int, int],
        bbox2: Tuple[int, int, int, int],
    ) -> float:
        """
        حساب نسبة التداخل العمودي بين مستطيلين.

        Returns: 0.0 (لا تداخل) → 1.0 (تداخل كامل)
        """
        _, y1, _, h1 = bbox1
        _, y2, _, h2 = bbox2

        top = max(y1, y2)
        bottom = min(y1 + h1, y2 + h2)

        overlap = max(0, bottom - top)
        min_height = min(h1, h2)

        if min_height == 0:
            return 0.0

        return overlap / min_height

    def _find_split_seam(self, components: List[dict]) -> float:
        """
        إيجاد أفضل نقطة فصل أفقية بين سطرين متداخلين.

        Algorithm:
          1. نجمع Y-centers لكل المكونات
          2. نبحث عن أكبر فجوة بين مراكز متتالية
          3. نقطة الفصل = منتصف أكبر فجوة
        """
        centers = sorted([c["cy"] for c in components])

        if len(centers) < 2:
            return centers[0] if centers else 0

        # Find the largest gap
        max_gap = 0
        split_y = centers[len(centers) // 2]  # Default: median

        for i in range(len(centers) - 1):
            gap = centers[i + 1] - centers[i]
            if gap > max_gap:
                max_gap = gap
                split_y = (centers[i] + centers[i + 1]) / 2.0

        return split_y

    # ------------------------------------------------------------------
    # Step 4: Build line images
    # ------------------------------------------------------------------

    def _build_text_line(
        self,
        gray: np.ndarray,
        group: List[dict],
        line_id: int,
        img_w: int,
        img_h: int,
    ) -> TextLine:
        """
        بناء صورة سطر نصي من مجموعة مكونات.
        """
        bbox = self._group_bbox(group)
        x, y, w, h = bbox

        # Add padding
        x1 = max(0, x - self._padding)
        y1 = max(0, y - self._padding)
        x2 = min(img_w, x + w + self._padding)
        y2 = min(img_h, y + h + self._padding)

        line_image = gray[y1:y2, x1:x2].copy()

        # Compute average component height
        heights = [c["h"] for c in group]
        avg_h = float(np.mean(heights)) if heights else 0.0

        # Confidence based on group coherence
        cy_values = [c["cy"] for c in group]
        cy_std = float(np.std(cy_values)) if len(cy_values) > 1 else 0.0
        median_h = float(np.median(heights)) if heights else 20.0

        # Low std relative to height = good line alignment
        if median_h > 0:
            alignment_quality = max(0.0, 1.0 - (cy_std / median_h))
        else:
            alignment_quality = 0.5

        return TextLine(
            line_id=line_id,
            bbox=(x1, y1, x2 - x1, y2 - y1),
            image=line_image,
            num_components=len(group),
            avg_component_height=round(avg_h, 2),
            confidence=round(alignment_quality, 4),
        )
