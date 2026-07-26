"""
Content Classifier — تصنيف ذكي لمنطقة الإجابة قبل إرسالها للنموذج.

المشكلة:
  إرسال كل منطقة إلى sherif1313 (3 مليار معامل) مكلف:
  - منطقة فارغة = 4 ثوانٍ ضائعة
  - منطقة فيها كتابة = 4 ثوانٍ مفيدة
  
  إذا عندنا 30 سؤال و10 تُركت فارغة → 40 ثانية ضائعة.

الحل الهندسي (Smart Pre-Classifier):
  قبل إرسال المنطقة للنموذج الثقيل:
  1. نحلل كثافة الحبر (Ink Density)
  2. نحلل المكونات المتصلة (Connected Components)
  3. نقيس التشتت المكاني (Spatial Distribution)
  4. نحسب طاقة الحواف (Edge Energy)
  
  القرار:
  - BLANK → تسجل "إجابة فارغة" فوراً (0 ms بدل 4000 ms)
  - SPARSE → تحذير "كتابة خفيفة" + إرسال للنموذج
  - NORMAL → إرسال مباشر للنموذج
  - DENSE → إرسال + تحذير "كتابة متزاحمة"

Architecture:
  ┌─────────────────────────────────────┐
  │         Content Classifier          │
  │                                     │
  │  ┌───────────────────────────────┐  │
  │  │  Feature Extraction           │  │
  │  │  ├── ink_density              │  │
  │  │  ├── edge_energy              │  │
  │  │  ├── component_analysis       │  │
  │  │  ├── spatial_distribution     │  │
  │  │  └── stroke_width_transform   │  │
  │  └───────────────────────────────┘  │
  │              ↓                      │
  │  ┌───────────────────────────────┐  │
  │  │  Decision Logic               │  │
  │  │  ├── BLANK (< 0.5% ink)       │  │
  │  │  ├── SPARSE (0.5-2% ink)      │  │
  │  │  ├── NORMAL (2-30% ink)       │  │
  │  │  └── DENSE (> 30% ink)        │  │
  │  └───────────────────────────────┘  │
  └─────────────────────────────────────┘

يعمل بدون GPU — OpenCV فقط — ~2ms لكل منطقة.
"""

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.recognition.content_classifier")


# ---------------------------------------------------------------------------
# Enums & Data structures
# ---------------------------------------------------------------------------

class ContentDensity(str, Enum):
    """مستوى كثافة المحتوى."""
    BLANK = "blank"        # فارغ تماماً
    SPARSE = "sparse"      # كتابة خفيفة جداً
    NORMAL = "normal"      # كتابة عادية
    DENSE = "dense"        # كتابة مزدحمة
    NOISE = "noise"        # ضوضاء وليس كتابة


@dataclass
class ClassificationResult:
    """نتيجة تصنيف منطقة واحدة."""
    question_id: int
    density: ContentDensity
    confidence: float
    should_send_to_htr: bool
    features: Dict[str, float] = field(default_factory=dict)
    reason: str = ""

    def to_dict(self) -> dict:
        return {
            "question_id": self.question_id,
            "density": self.density.value,
            "confidence": round(self.confidence, 4),
            "should_send_to_htr": self.should_send_to_htr,
            "features": {k: round(v, 4) for k, v in self.features.items()},
            "reason": self.reason,
        }


# ---------------------------------------------------------------------------
# Content Classifier Engine
# ---------------------------------------------------------------------------

class ContentClassifierEngine(BaseEngine):
    """
    محرك تصنيف المحتوى — يقرر هل المنطقة فيها كتابة أم فارغة.

    يعمل بدون GPU (OpenCV فقط) — ~2ms لكل منطقة.
    يوفّر وقت GPU الثقيل بتخطي المناطق الفارغة.

    Parameters:
        blank_threshold: حد كثافة الحبر لاعتبار المنطقة فارغة
        sparse_threshold: حد الكتابة الخفيفة
        dense_threshold: حد الكتابة المزدحمة
        min_component_area: أصغر مكوّن متصل يُحسب (بيكسل²)
        min_components_for_text: أقل عدد مكونات لاعتبار المنطقة فيها نص
    """

    def __init__(
        self,
        blank_threshold: float = 0.005,
        sparse_threshold: float = 0.02,
        dense_threshold: float = 0.30,
        min_component_area: int = 8,
        min_components_for_text: int = 3,
    ):
        self._blank_th = blank_threshold
        self._sparse_th = sparse_threshold
        self._dense_th = dense_threshold
        self._min_comp_area = min_component_area
        self._min_comps = min_components_for_text
        super().__init__()

    @property
    def engine_name(self) -> str:
        return "content_classifier"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        تصنيف مناطق الإجابة.

        Args:
            input_data: {
                "regions": [
                    {"question_id": 1, "image": np.ndarray},
                    {"question_id": 2, "image": np.ndarray},
                ]
            }

        Returns:
            EngineResult with classification for each region.
        """
        start_time = time.perf_counter()
        regions = input_data.get("regions", [])

        if not regions:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=["No regions provided"],
            )

        results: List[ClassificationResult] = []
        blank_count = 0
        skip_count = 0

        for region_data in regions:
            q_id = region_data.get("question_id", 0)
            image = region_data.get("image")

            if image is None or image.size == 0:
                results.append(ClassificationResult(
                    question_id=q_id,
                    density=ContentDensity.BLANK,
                    confidence=1.0,
                    should_send_to_htr=False,
                    reason="No image data",
                ))
                blank_count += 1
                skip_count += 1
                continue

            classification = self._classify_region(image, q_id)
            results.append(classification)

            if not classification.should_send_to_htr:
                skip_count += 1
            if classification.density == ContentDensity.BLANK:
                blank_count += 1

        elapsed = (time.perf_counter() - start_time) * 1000

        logger.info(
            "ContentClassifier: %d regions | %d blank | %d skipped | time=%.1fms",
            len(regions), blank_count, skip_count, elapsed,
        )

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=sum(r.confidence for r in results) / max(len(results), 1),
            data={
                "classifications": [r.to_dict() for r in results],
                "total_regions": len(regions),
                "blank_count": blank_count,
                "skip_count": skip_count,
                "htr_required": len(regions) - skip_count,
                "time_saved_estimate_ms": skip_count * 4000,  # ~4s per skipped region
            },
            provider_used="opencv_classifier",
        )

    # ------------------------------------------------------------------
    # Core classification
    # ------------------------------------------------------------------

    def _classify_region(
        self, image: np.ndarray, question_id: int
    ) -> ClassificationResult:
        """
        تصنيف منطقة إجابة واحدة.

        يستخرج 5 مؤشرات ويقرر بناءً عليها:
          1. ink_density — كثافة الحبر
          2. edge_energy — طاقة الحواف
          3. component_count — عدد المكونات المتصلة
          4. spatial_coverage — التوزع المكاني
          5. stroke_consistency — تجانس سُمك الخط
        """
        # Prepare
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        h, w = gray.shape
        total_pixels = h * w

        # --- Feature 1: Ink Density ---
        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 25, 12
        )
        ink_pixels = cv2.countNonZero(binary)
        ink_density = ink_pixels / max(total_pixels, 1)

        # --- Feature 2: Edge Energy ---
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        edge_energy = float(np.mean(np.abs(laplacian)))

        # --- Feature 3: Connected Components ---
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            binary, connectivity=8
        )
        # Skip background (label 0), filter tiny noise
        component_areas = stats[1:, cv2.CC_STAT_AREA]
        valid_components = component_areas[component_areas >= self._min_comp_area]
        num_valid = len(valid_components)

        # --- Feature 4: Spatial Coverage ---
        # Divide image into 3x3 grid, check how many cells have ink
        spatial_coverage = self._compute_spatial_coverage(binary)

        # --- Feature 5: Stroke Consistency ---
        # If ink exists, check if strokes are consistent (handwriting)
        # vs random noise (specks, scanner artifacts)
        stroke_consistency = self._compute_stroke_consistency(
            binary, component_areas, stats[1:]
        )

        features = {
            "ink_density": ink_density,
            "edge_energy": edge_energy,
            "component_count": float(num_valid),
            "spatial_coverage": spatial_coverage,
            "stroke_consistency": stroke_consistency,
        }

        # --- Decision Logic ---
        return self._make_decision(question_id, features)

    def _compute_spatial_coverage(self, binary: np.ndarray) -> float:
        """
        حساب التوزع المكاني — كم نسبة الشبكة 3×3 فيها حبر؟

        ┌───┬───┬───┐
        │ ✅│   │ ✅│  = 5/9 = 0.56 (كتابة منتشرة)
        ├───┼───┼───┤
        │ ✅│ ✅│   │
        ├───┼───┼───┤
        │   │ ✅│   │
        └───┴───┴───┘
        """
        h, w = binary.shape
        grid_rows, grid_cols = 3, 3
        cell_h, cell_w = h // grid_rows, w // grid_cols

        if cell_h == 0 or cell_w == 0:
            return 0.0

        cells_with_ink = 0
        total_cells = grid_rows * grid_cols

        for row in range(grid_rows):
            for col in range(grid_cols):
                y1 = row * cell_h
                y2 = min((row + 1) * cell_h, h)
                x1 = col * cell_w
                x2 = min((col + 1) * cell_w, w)

                cell = binary[y1:y2, x1:x2]
                cell_ink = cv2.countNonZero(cell)
                cell_density = cell_ink / max(cell.size, 1)

                if cell_density > 0.003:  # At least 0.3% ink
                    cells_with_ink += 1

        return cells_with_ink / total_cells

    def _compute_stroke_consistency(
        self,
        binary: np.ndarray,
        component_areas: np.ndarray,
        all_stats: np.ndarray,
    ) -> float:
        """
        حساب تجانس سُمك الخط — يفرّق بين كتابة يدوية وضوضاء.

        الكتابة اليدوية: المكونات لها أحجام متقاربة نسبياً
        الضوضاء: أحجام عشوائية جداً (بعضها 1 بيكسل وبعضها 1000)

        Returns:
            0.0 (ضوضاء عشوائية) → 1.0 (كتابة منتظمة)
        """
        valid_mask = component_areas >= self._min_comp_area
        valid_areas = component_areas[valid_mask]

        if len(valid_areas) < 2:
            return 0.0

        # Use coefficient of variation (std/mean)
        mean_area = float(np.mean(valid_areas))
        std_area = float(np.std(valid_areas))

        if mean_area == 0:
            return 0.0

        cv = std_area / mean_area  # Coefficient of variation

        # Low CV = consistent sizes = likely handwriting
        # High CV = random sizes = likely noise
        # CV < 1.0 → consistency > 0.5
        # CV > 3.0 → consistency ≈ 0
        consistency = max(0.0, 1.0 - (cv / 3.0))

        # Also check aspect ratio consistency
        if len(all_stats) >= 2:
            widths = all_stats[valid_mask, cv2.CC_STAT_WIDTH]
            heights = all_stats[valid_mask, cv2.CC_STAT_HEIGHT]

            if len(widths) > 0 and len(heights) > 0:
                with np.errstate(divide='ignore', invalid='ignore'):
                    aspects = np.where(
                        heights > 0,
                        widths.astype(float) / heights.astype(float),
                        1.0,
                    )
                aspect_cv = float(np.std(aspects) / max(np.mean(aspects), 0.01))
                aspect_consistency = max(0.0, 1.0 - (aspect_cv / 2.0))
                consistency = (consistency + aspect_consistency) / 2.0

        return round(consistency, 4)

    # ------------------------------------------------------------------
    # Decision logic
    # ------------------------------------------------------------------

    def _make_decision(
        self, question_id: int, features: dict
    ) -> ClassificationResult:
        """
        اتخاذ القرار النهائي بناءً على المؤشرات.

        Priority rules:
        1. Very low ink + low components → BLANK
        2. Low ink + some components + low consistency → NOISE
        3. Low ink + components + good consistency → SPARSE
        4. Normal ink → NORMAL
        5. High ink → DENSE
        """
        ink = features["ink_density"]
        edges = features["edge_energy"]
        comps = features["component_count"]
        coverage = features["spatial_coverage"]
        consistency = features["stroke_consistency"]

        # Rule 1: BLANK — almost no ink at all
        if ink < self._blank_th and comps < self._min_comps:
            return ClassificationResult(
                question_id=question_id,
                density=ContentDensity.BLANK,
                confidence=min(0.95, 1.0 - ink * 100),
                should_send_to_htr=False,
                features=features,
                reason=f"Ink density {ink:.4f} < {self._blank_th} and {int(comps)} components",
            )

        # Rule 2: NOISE — some marks but not handwriting
        if ink < self._sparse_th and consistency < 0.2 and comps < 5:
            return ClassificationResult(
                question_id=question_id,
                density=ContentDensity.NOISE,
                confidence=0.70,
                should_send_to_htr=False,
                features=features,
                reason=f"Low consistency ({consistency:.2f}) suggests noise, not handwriting",
            )

        # Rule 3: SPARSE — faint or minimal writing
        if ink < self._sparse_th:
            return ClassificationResult(
                question_id=question_id,
                density=ContentDensity.SPARSE,
                confidence=0.75,
                should_send_to_htr=True,
                features=features,
                reason=f"Sparse writing detected (ink={ink:.4f}, comps={int(comps)})",
            )

        # Rule 4: DENSE — very crowded writing
        if ink > self._dense_th:
            return ClassificationResult(
                question_id=question_id,
                density=ContentDensity.DENSE,
                confidence=0.85,
                should_send_to_htr=True,
                features=features,
                reason=f"Dense writing (ink={ink:.4f}), may need careful segmentation",
            )

        # Rule 5: NORMAL — standard handwriting
        return ClassificationResult(
            question_id=question_id,
            density=ContentDensity.NORMAL,
            confidence=0.90,
            should_send_to_htr=True,
            features=features,
            reason=f"Normal handwriting (ink={ink:.4f}, coverage={coverage:.2f})",
        )
