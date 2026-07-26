"""
Layout Engine Provider — Page structure analysis and region mapping.

Pipeline:
  Aligned Image
       ↓
  Barcode Detection (pyzbar / QR)
       ↓
  Parse barcode → student_id + template_id + exam_version
       ↓
  Region mapping via template coordinates (scaled to pixels via expected DPI)
       ↓
  Output: mapped regions + barcode data + template match
"""

import logging
import os

import cv2
import numpy as np

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.layout")

MM_TO_INCH = 25.4


class OpenCVLayoutEngine(BaseEngine):
    """
    Layout analysis using OpenCV.
    Detects barcode region and maps template regions onto the aligned image.
    """

    @property
    def engine_name(self) -> str:
        return "layout"

    def _mm_to_px(self, mm: float, dpi: int) -> int:
        """Helper to convert mm coordinates to pixels."""
        return int(mm * (dpi / MM_TO_INCH))

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Analyze the layout of an aligned paper.

        Args:
            input_data: {
                "image_path": path to aligned image,
                "alignment_result": result from alignment engine
            }
            context: {"template": {...}}
        """
        image_path = input_data.get("image_path")
        if not image_path or not os.path.exists(image_path):
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=[f"Image not found: {image_path}"],
            )

        image = cv2.imread(image_path)
        if image is None:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=["Failed to load image"],
            )

        template = (context or {}).get("template", {})
        dpi = template.get("expected_scan_dpi", 300)

        # Step 1: Try to read barcode
        barcode_data = self._detect_barcode(image, template, dpi)

        # Step 2: Map template regions
        detected_regions = self._map_regions(image, template, dpi)

        # Confidence based on barcode + region detection
        confidence = self._calculate_confidence(barcode_data, detected_regions, template)

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=confidence,
            data={
                "barcode_value": barcode_data.get("value", ""),
                "barcode_type": barcode_data.get("type", ""),
                "student_id_from_barcode": barcode_data.get("student_id", ""),
                "template_id_from_barcode": barcode_data.get("template_id", ""),
                "exam_version": barcode_data.get("version", ""),
                "detected_regions": detected_regions,
                "template_id": template.get("template_id", ""),
            },
            provider_used="opencv",
        )

    def _detect_barcode(self, image: np.ndarray, template: dict, dpi: int) -> dict:
        """
        Detect and decode barcode from the image.
        Uses the template's barcode_region (converted from mm to pixels) if available.
        """
        barcode_region = template.get("barcode_region")

        # Crop to barcode region if template defines it
        if barcode_region:
            dx = barcode_region.get("dx_mm", 0.0)
            dy = barcode_region.get("dy_mm", 0.0)
            w_mm = barcode_region.get("width_mm", 0.0)
            h_mm = barcode_region.get("height_mm", 0.0)
            
            x = self._mm_to_px(dx, dpi)
            y = self._mm_to_px(dy, dpi)
            w = self._mm_to_px(w_mm, dpi)
            h = self._mm_to_px(h_mm, dpi)
            
            # Bound ROI to image size
            img_h, img_w = image.shape[:2]
            x = max(0, min(x, img_w - 1))
            y = max(0, min(y, img_h - 1))
            w = max(1, min(w, img_w - x))
            h = max(1, min(h, img_h - y))
            
            roi = image[y:y+h, x:x+w]
        else:
            roi = image
            
        # Try zxing-cpp if available
        try:
            import zxingcpp
            
            # Crop to barcode region if template defines it, with padding
            if barcode_region:
                dx = barcode_region.get("dx_mm", 0.0)
                dy = barcode_region.get("dy_mm", 0.0)
                w_mm = barcode_region.get("width_mm", 0.0)
                h_mm = barcode_region.get("height_mm", 0.0)
                
                x = self._mm_to_px(dx, dpi)
                y = self._mm_to_px(dy, dpi)
                w = self._mm_to_px(w_mm, dpi)
                h = self._mm_to_px(h_mm, dpi)
                
                # Add 100px padding for quiet zone
                pad = 100
                img_h, img_w = image.shape[:2]
                x1 = max(0, x - pad)
                y1 = max(0, y - pad)
                x2 = min(img_w, x + w + pad)
                y2 = min(img_h, y + h + pad)
                
                roi = image[y1:y2, x1:x2]
            else:
                roi = image

            barcodes = zxingcpp.read_barcodes(roi)

            if barcodes:
                barcode = barcodes[0]
                raw_data = barcode.text
                barcode_type = barcode.format.name

                # Parse barcode data
                parsed = self._parse_barcode_data(raw_data)
                parsed["value"] = raw_data
                parsed["type"] = barcode_type
                return parsed

        except ImportError:
            logger.warning("zxingcpp not installed — barcode detection skipped")
        except Exception as e:
            logger.warning("zxingcpp detection failed: %s", str(e))

        return {"value": "", "type": "", "student_id": "", "template_id": "", "version": ""}

    def _parse_barcode_data(self, raw_data: str) -> dict:
        """
        Parse barcode content.
        Expected format: "STUDENT_ID|TEMPLATE_ID|VERSION"
        Or JSON: {"student_id": "...", "template_id": "...", "version": "A"}
        """
        result = {"student_id": "", "template_id": "", "version": ""}

        # Try JSON format first
        try:
            import json
            data = json.loads(raw_data)
            result["student_id"] = str(data.get("student_id", ""))
            result["template_id"] = str(data.get("template_id", ""))
            result["version"] = str(data.get("version", ""))
            return result
        except (json.JSONDecodeError, TypeError):
            pass

        # Try pipe-delimited format
        parts = raw_data.split("|")
        if len(parts) >= 1:
            result["student_id"] = parts[0].strip()
        if len(parts) >= 2:
            result["template_id"] = parts[1].strip()
        if len(parts) >= 3:
            result["version"] = parts[2].strip()

        return result

    def _map_regions(self, image: np.ndarray, template: dict, dpi: int) -> list:
        """
        Map template-defined regions onto the image.
        Validates that each region falls within image bounds.
        """
        regions = []
        h, w = image.shape[:2]

        # MCQ regions
        for q in template.get("mcq_questions", []):
            for choice in q.get("choices", []):
                # We check the base bubble region
                region = choice.get("bubble_region", {})
                dx = region.get("dx_mm", 0.0)
                dy = region.get("dy_mm", 0.0)
                w_mm = region.get("width_mm", 0.0)
                h_mm = region.get("height_mm", 0.0)
                
                rx = self._mm_to_px(dx, dpi)
                ry = self._mm_to_px(dy, dpi)
                rw = self._mm_to_px(w_mm, dpi)
                rh = self._mm_to_px(h_mm, dpi)

                in_bounds = 0 <= rx < w and 0 <= ry < h and rx + rw <= w and ry + rh <= h

                if not in_bounds:
                    logger.warning(
                        "MCQ Q%s choice %s bubble region out of bounds: (%d,%d,%d,%d) vs image (%d,%d)",
                        q.get("question_id"), choice.get("choice"),
                        rx, ry, rw, rh, w, h
                    )

            regions.append({
                "type": "mcq_question",
                "question_id": q.get("question_id"),
                "choices_count": len(q.get("choices", [])),
                "choices": q.get("choices", []),
            })

        # Essay regions
        for essay in template.get("essay_regions", []):
            region = essay.get("region", {})
            dx = region.get("dx_mm", 0.0)
            dy = region.get("dy_mm", 0.0)
            w_mm = region.get("width_mm", 0.0)
            h_mm = region.get("height_mm", 0.0)
            
            rx = self._mm_to_px(dx, dpi)
            ry = self._mm_to_px(dy, dpi)
            rw = self._mm_to_px(w_mm, dpi)
            rh = self._mm_to_px(h_mm, dpi)
            
            regions.append({
                "type": "essay_region",
                "question_id": essay.get("question_id"),
                "region": region,
            })

        return regions

    def _calculate_confidence(self, barcode_data: dict, regions: list, template: dict) -> float:
        """Calculate layout confidence based on detection success."""
        score = 0.0
        total = 0.0

        # Barcode detection (30% weight)
        total += 0.30
        if barcode_data.get("value"):
            score += 0.30

        # Region mapping (70% weight)
        expected_regions = len(template.get("mcq_questions", [])) + len(template.get("essay_regions", []))
        if expected_regions > 0:
            total += 0.70
            mapped_ratio = len(regions) / expected_regions
            score += 0.70 * min(mapped_ratio, 1.0)
        else:
            total += 0.70
            score += 0.70  # No regions expected = fully passed

        return round(score / total if total > 0 else 0.0, 4)
