"""
Modality Router — تحديد نوع المحتوى في كل منطقة إجابة.

المرحلة [9] في Pipeline — تعمل بعد Answer Region Extraction وقبل Recognition.

لماذا هذه المرحلة حرجة؟
  الطالب يكتب في نفس الإجابة:
  - نص عربي
  - معادلة رياضية (x² + 2x = 0)
  - أرقام (الجواب: 42)
  - نص إنجليزي (Newton's Law)
  - رسم بياني أو جدول

  كل نوع يحتاج معالجة مختلفة:
  - النص العربي → QwenVL مع prompt عربي
  - النص الإنجليزي → TrOCR أو QwenVL مع prompt إنجليزي
  - المعادلات → prompt رياضيات متخصص
  - الرسوم → "diagram detected" بدون OCR

الموجه (Router) يحلل الصورة ويقرر أي نموذج وأي prompt يستخدم.

Approach:
  نستخدم تحليل بصري (Computer Vision) بدون AI model:
  1. Ink Density Analysis — كثافة الكتابة
  2. Connected Component Analysis — شكل المكونات المتصلة
  3. Character Width/Height Ratio — نسبة عرض/ارتفاع الحروف
  4. Horizontal vs Vertical Lines — خطوط أفقية وعمودية (جداول)
  5. Symbol Detection — كشف الرموز الرياضية
"""

import logging
import time
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import cv2
import numpy as np

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.recognition")


class ContentType(str, Enum):
    """أنواع المحتوى التي يمكن أن تكتشفها الموجه."""
    ARABIC_TEXT = "arabic_text"
    ENGLISH_TEXT = "english_text"
    MIXED_TEXT = "mixed_text"
    MATHEMATICAL = "mathematical"
    NUMERICAL = "numerical"
    TABLE = "table"
    DIAGRAM = "diagram"
    EMPTY = "empty"
    UNKNOWN = "unknown"


@dataclass
class ModalityDecision:
    """قرار الموجه لمنطقة واحدة."""
    primary_type: ContentType
    secondary_types: List[ContentType] = field(default_factory=list)
    confidence: float = 0.0
    recommended_model: str = ""
    recommended_prompt: str = ""
    features: Dict[str, float] = field(default_factory=dict)


class ModalityRouterEngine(BaseEngine):
    """
    محرك توجيه المحتوى — يحلل كل منطقة إجابة ويقرر:
    1. ما نوع المحتوى (عربي/إنجليزي/رياضيات/...)
    2. أي نموذج يستخدم
    3. أي prompt يستخدم

    يعمل بـ Computer Vision فقط (لا يحتاج GPU).
    """

    # Model recommendations per content type
    MODEL_MAP = {
        ContentType.ARABIC_TEXT: {
            "model": "qwen_vl",
            "prompt": (
                "استخرج النص العربي المكتوب بخط اليد من هذه الصورة بدقة تامة. "
                "أخرج النص فقط بدون أي شرح."
            ),
        },
        ContentType.ENGLISH_TEXT: {
            "model": "trocr",
            "prompt": "Extract handwritten English text exactly as written.",
        },
        ContentType.MIXED_TEXT: {
            "model": "qwen_vl",
            "prompt": (
                "Extract all handwritten text from this image. "
                "The text may contain Arabic, English, or both. "
                "Preserve the original language. Output only the text."
            ),
        },
        ContentType.MATHEMATICAL: {
            "model": "qwen_vl",
            "prompt": (
                "Extract the mathematical expression or equation from this image. "
                "Use plain text notation (e.g., x^2 + 2x = 0). "
                "Output only the math expression."
            ),
        },
        ContentType.NUMERICAL: {
            "model": "qwen_vl",
            "prompt": "Extract all numbers and digits from this image. Output only the numbers.",
        },
        ContentType.TABLE: {
            "model": "qwen_vl",
            "prompt": (
                "This image contains a handwritten table. "
                "Extract the table content row by row, separating columns with |. "
                "Output only the table content."
            ),
        },
        ContentType.DIAGRAM: {
            "model": "qwen_vl",
            "prompt": (
                "This image contains a diagram or drawing. "
                "Describe what you see briefly, and extract any labels or text."
            ),
        },
    }

    @property
    def engine_name(self) -> str:
        return "modality_router"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        تحليل مناطق الإجابات وتحديد نوع المحتوى لكل منطقة.

        Args:
            input_data: {
                "image_path": path to aligned image,
                "regions": [{"question_id": 1, "image": np.ndarray}, ...]
            }
        """
        regions = input_data.get("regions", [])
        image_path = input_data.get("image_path")

        if not regions and not image_path:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=["No regions or image provided"],
            )

        decisions = []
        for region_data in regions:
            q_id = region_data.get("question_id", 0)
            region_img = region_data.get("image")

            if region_img is None:
                decisions.append({
                    "question_id": q_id,
                    "decision": ModalityDecision(
                        primary_type=ContentType.EMPTY
                    ).__dict__,
                })
                continue

            decision = self._analyze_region(region_img)
            decisions.append({
                "question_id": q_id,
                "decision": {
                    "primary_type": decision.primary_type.value,
                    "secondary_types": [t.value for t in decision.secondary_types],
                    "confidence": decision.confidence,
                    "recommended_model": decision.recommended_model,
                    "recommended_prompt": decision.recommended_prompt,
                    "features": decision.features,
                },
            })

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=1.0,
            data={"decisions": decisions},
            provider_used="opencv",
        )

    def _analyze_region(self, image: np.ndarray) -> ModalityDecision:
        """
        تحليل منطقة واحدة وتحديد نوع المحتوى.

        Features extracted:
        1. ink_density — كثافة الحبر
        2. aspect_ratio — نسبة عرض/ارتفاع المكونات
        3. component_count — عدد المكونات المتصلة
        4. h_line_ratio — نسبة الخطوط الأفقية (جداول)
        5. v_line_ratio — نسبة الخطوط العمودية (جداول)
        6. symbol_density — كثافة الرموز الصغيرة (رياضيات)
        7. text_direction — اتجاه النص (RTL = عربي)
        """
        start = time.perf_counter()

        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        h, w = gray.shape

        # Binarize
        _, binary = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
        )

        # Feature 1: Ink density
        ink_density = cv2.countNonZero(binary) / binary.size

        if ink_density < 0.008:
            return ModalityDecision(
                primary_type=ContentType.EMPTY,
                confidence=0.95,
                features={"ink_density": round(ink_density, 4)},
            )

        # Feature 2-3: Connected components analysis
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            binary, connectivity=8
        )
        # Skip background (label 0)
        component_areas = stats[1:, cv2.CC_STAT_AREA]
        component_widths = stats[1:, cv2.CC_STAT_WIDTH]
        component_heights = stats[1:, cv2.CC_STAT_HEIGHT]

        num_components = len(component_areas)
        if num_components == 0:
            return ModalityDecision(
                primary_type=ContentType.EMPTY,
                confidence=0.90,
            )

        # Filter tiny noise components
        min_area = max(w * h * 0.0001, 4)
        valid_mask = component_areas > min_area
        valid_areas = component_areas[valid_mask]
        valid_widths = component_widths[valid_mask]
        valid_heights = component_heights[valid_mask]

        if len(valid_areas) == 0:
            return ModalityDecision(
                primary_type=ContentType.EMPTY,
                confidence=0.85,
            )

        # Aspect ratios
        with np.errstate(divide='ignore', invalid='ignore'):
            aspect_ratios = np.where(
                valid_heights > 0,
                valid_widths.astype(float) / valid_heights.astype(float),
                1.0,
            )
        mean_aspect = float(np.mean(aspect_ratios))
        median_area = float(np.median(valid_areas))

        # Feature 4-5: Line detection (for tables)
        h_line_ratio, v_line_ratio = self._detect_table_lines(binary)

        # Feature 6: Small symbol density (math indicators)
        small_threshold = median_area * 0.3
        small_components = np.sum(valid_areas < small_threshold)
        symbol_density = small_components / max(len(valid_areas), 1)

        # Feature 7: Text direction (RTL indicator)
        text_direction = self._estimate_text_direction(centroids[1:], valid_mask)

        features = {
            "ink_density": round(ink_density, 4),
            "num_components": int(num_components),
            "valid_components": int(len(valid_areas)),
            "mean_aspect_ratio": round(mean_aspect, 4),
            "median_area": round(median_area, 2),
            "h_line_ratio": round(h_line_ratio, 4),
            "v_line_ratio": round(v_line_ratio, 4),
            "symbol_density": round(symbol_density, 4),
            "text_direction": text_direction,
        }

        # Decision logic
        content_type = self._classify_content(features)

        # Get model recommendation
        model_info = self.MODEL_MAP.get(content_type, self.MODEL_MAP[ContentType.MIXED_TEXT])

        elapsed = (time.perf_counter() - start) * 1000
        logger.debug(
            "Modality analysis: %s (%.1fms) | features=%s",
            content_type.value, elapsed, features
        )

        return ModalityDecision(
            primary_type=content_type,
            confidence=0.80,
            recommended_model=model_info["model"],
            recommended_prompt=model_info["prompt"],
            features=features,
        )

    def _detect_table_lines(self, binary: np.ndarray) -> Tuple[float, float]:
        """كشف خطوط الجداول (أفقية وعمودية)."""
        h, w = binary.shape

        # Horizontal lines
        h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(w // 4, 30), 1))
        h_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, h_kernel)
        h_ratio = cv2.countNonZero(h_lines) / max(cv2.countNonZero(binary), 1)

        # Vertical lines
        v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(h // 4, 30)))
        v_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, v_kernel)
        v_ratio = cv2.countNonZero(v_lines) / max(cv2.countNonZero(binary), 1)

        return h_ratio, v_ratio

    def _estimate_text_direction(
        self, centroids: np.ndarray, valid_mask: np.ndarray
    ) -> str:
        """
        تقدير اتجاه النص — RTL (عربي) أو LTR (إنجليزي).

        يحلل ترتيب مراكز المكونات المتصلة على المحور الأفقي.
        إذا كانت المكونات تتناقص من اليمين لليسار → RTL.
        """
        valid_centroids = centroids[valid_mask]
        if len(valid_centroids) < 3:
            return "unknown"

        # Sort by y (rows), then check x direction within each row
        sorted_by_y = valid_centroids[valid_centroids[:, 1].argsort()]

        # Split into approximate rows (cluster by y)
        row_height = np.median(np.diff(sorted_by_y[:, 1])) if len(sorted_by_y) > 1 else 20
        row_height = max(row_height, 10)

        rtl_votes = 0
        ltr_votes = 0

        current_row = [sorted_by_y[0]]
        for i in range(1, len(sorted_by_y)):
            if sorted_by_y[i, 1] - current_row[0][1] < row_height * 1.5:
                current_row.append(sorted_by_y[i])
            else:
                # Analyze this row
                if len(current_row) >= 2:
                    row_xs = [c[0] for c in current_row]
                    if row_xs[0] > row_xs[-1]:
                        rtl_votes += 1
                    else:
                        ltr_votes += 1
                current_row = [sorted_by_y[i]]

        # Last row
        if len(current_row) >= 2:
            row_xs = [c[0] for c in current_row]
            if row_xs[0] > row_xs[-1]:
                rtl_votes += 1
            else:
                ltr_votes += 1

        if rtl_votes > ltr_votes:
            return "rtl"
        elif ltr_votes > rtl_votes:
            return "ltr"
        return "mixed"

    def _classify_content(self, features: dict) -> ContentType:
        """
        تصنيف نوع المحتوى بناءً على الميزات المستخرجة.

        Rules (in priority order):
        1. Table: high h_line + v_line ratios
        2. Diagram: very low component count + irregular shapes
        3. Mathematical: high symbol density + small components
        4. Numerical: very few components + compact
        5. Arabic: RTL direction
        6. English: LTR direction
        7. Mixed: inconclusive
        """
        h_lines = features.get("h_line_ratio", 0)
        v_lines = features.get("v_line_ratio", 0)
        symbol_density = features.get("symbol_density", 0)
        direction = features.get("text_direction", "unknown")
        num_components = features.get("valid_components", 0)
        ink_density = features.get("ink_density", 0)

        # Rule 1: Table detection
        if h_lines > 0.05 and v_lines > 0.05:
            return ContentType.TABLE

        # Rule 2: Diagram (very few components, high ink density, irregular)
        if num_components < 5 and ink_density > 0.15:
            return ContentType.DIAGRAM

        # Rule 3: Mathematical content
        if symbol_density > 0.4:
            return ContentType.MATHEMATICAL

        # Rule 4: Numerical (few small components)
        if num_components < 8 and features.get("mean_aspect_ratio", 1.0) < 0.8:
            return ContentType.NUMERICAL

        # Rule 5-6: Language direction
        if direction == "rtl":
            return ContentType.ARABIC_TEXT
        elif direction == "ltr":
            return ContentType.ENGLISH_TEXT

        # Default: mixed
        return ContentType.MIXED_TEXT
