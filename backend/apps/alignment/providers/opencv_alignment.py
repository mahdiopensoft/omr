"""
OpenCV Alignment Provider — Classical image registration using fiducial marks.

Pipeline:
  Raw Scanned Image
       ↓
  Grayscale + Gaussian Blur
       ↓
  Adaptive Threshold (binary)
       ↓
  Contour Detection → Find black squares/circles (fiducials)
       ↓
  Sort & Match to template fiducial positions (scaled to pixels via expected DPI)
       ↓
  Compute Homography Matrix (cv2.findHomography)
       ↓
  Perspective Transform (cv2.warpPerspective) to target dimensions
       ↓
  Normalized Image (matches template geometry exactly in high resolution)

This is the most critical step. Without proper alignment,
OMR and HTR engines will read wrong regions.
"""

import logging
import os
import time
import uuid

import cv2
import numpy as np

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.alignment")

MM_TO_INCH = 25.4


class OpenCVAlignmentEngine(BaseEngine):
    """
    Alignment engine using OpenCV for fiducial mark detection
    and perspective correction via homography.
    """

    @property
    def engine_name(self) -> str:
        return "alignment"

    def _mm_to_px(self, mm: float, dpi: int) -> int:
        """Helper to convert mm coordinates to pixels."""
        return int(mm * (dpi / MM_TO_INCH))

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Align a scanned paper image.

        Args:
            input_data: {"image_path": "/path/to/scanned_paper.png"}
            context: {"template": {...template_data with fiducial_marks...}}

        Returns:
            EngineResult with aligned image path and homography matrix.
        """
        image_path = input_data.get("image_path")
        if not image_path or not os.path.exists(image_path):
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=[f"Image not found: {image_path}"],
            )

        template_raw = (context or {}).get("template", {})
        if hasattr(template_raw, "model_dump"):
            template = template_raw.model_dump()
        elif isinstance(template_raw, dict):
            template = template_raw
        else:
            template = {}
            
        template_fiducials = template.get("fiducial_marks") or template.get("fiducials", [])
        scan_dpi = template.get("expected_scan_dpi", 300)

        # Load image
        image = cv2.imread(image_path)
        if image is None:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=["Failed to load image"],
            )

        # Step 1: Detect fiducial marks in the scanned image
        detected_fiducials = self._detect_fiducials(image)

        if len(detected_fiducials) < 3:
            logger.warning("Fiducial marks detection failed (<3 marks found: %d). Routing to review queue.", len(detected_fiducials))
            return EngineResult(
                engine_name=self.engine_name,
                status="warning",
                confidence=0.2,
                errors=[f"Insufficient fiducial marks detected: found {len(detected_fiducials)}, required at least 3"],
                data={
                    "transformed_image_path": image_path,
                    "homography_matrix": np.eye(3).tolist(),
                    "rotation_angle": 0.0,
                    "fiducials_detected": len(detected_fiducials),
                    "fiducials_expected": 4,
                    "fiducials_positions": [],
                },
                provider_used="opencv",
            )

        # Step 2: Match detected fiducials with template positions (converted to pixels)
        if template_fiducials:
            src_points, dst_points = self._match_fiducials(
                detected_fiducials, template_fiducials, scan_dpi, image.shape[1], image.shape[0]
            )
        else:
            # Fallback: use detected corners directly
            src_points, dst_points = self._auto_corner_mapping(
                detected_fiducials, image.shape
            )

        # Step 3: Compute homography matrix
        homography_matrix, mask = cv2.findHomography(
            src_points, dst_points, cv2.RANSAC, 5.0
        )

        if homography_matrix is None:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                confidence=0.1,
                errors=["Failed to compute homography matrix"],
                provider_used="opencv",
            )

        # Step 4: Apply perspective transformation to ideal paper bounds
        paper_w_mm = template.get("paper_width_mm", 210.0)
        paper_h_mm = template.get("paper_height_mm", 297.0)
        
        ideal_w_px = self._mm_to_px(paper_w_mm, scan_dpi)
        ideal_h_px = self._mm_to_px(paper_h_mm, scan_dpi)

        aligned_image = cv2.warpPerspective(image, homography_matrix, (ideal_w_px, ideal_h_px))

        # Step 5: Save aligned image
        output_dir = os.path.dirname(image_path)
        aligned_filename = f"aligned_{uuid.uuid4().hex[:8]}.png"
        aligned_path = os.path.join(output_dir, aligned_filename)
        cv2.imwrite(aligned_path, aligned_image)

        # Calculate confidence based on fiducial detection quality
        confidence = self._calculate_confidence(
            detected_fiducials, template_fiducials, homography_matrix
        )

        # Calculate rotation angle from homography
        rotation_angle = self._extract_rotation(homography_matrix)

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=confidence,
            data={
                "transformed_image_path": aligned_path,
                "homography_matrix": homography_matrix.tolist(),
                "rotation_angle": rotation_angle,
                "fiducials_detected": len(detected_fiducials),
                "fiducials_expected": len(template_fiducials) or 4,
                "fiducials_positions": [
                    {"x": float(f[0]), "y": float(f[1])} for f in detected_fiducials
                ],
                "image_dimensions": {"width": ideal_w_px, "height": ideal_h_px},
            },
            provider_used="opencv",
        )

    def _detect_fiducials(self, image: np.ndarray) -> list:
        """
        Detect fiducial marks (solid black squares/circles) in the image.

        Uses adaptive thresholding and contour analysis to find
        dark rectangular/square markers at the corners of the page.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Apply CLAHE to equalize illumination (contrast enhancement)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray = clahe.apply(gray)

        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # Adaptive threshold to handle uneven lighting from scanners
        # Use a large block size (e.g. 151) to prevent hollowing out large solid black fiducial circles
        binary = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 151, 10
        )

        # Find contours
        contours, _ = cv2.findContours(
            binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        h, w = image.shape[:2]
        image_area = h * w

        fiducial_candidates = []

        for contour in contours:
            x, y, cw, ch = cv2.boundingRect(contour)
            bbox_area = cw * ch

            # Fiducial marks are typically 0.01% to 1.5% of total page image area
            if bbox_area < image_area * 0.0001 or bbox_area > image_area * 0.015:
                continue

            # Check for square/circle-like aspect ratio or wide timing marks
            aspect_ratio = float(cw) / ch if ch > 0 else 0

            # Allow aspect ratio up to 2.5 for timing marks
            if 0.65 < aspect_ratio < 2.55:
                hull = cv2.convexHull(contour)
                hull_area = cv2.contourArea(hull)
                area = cv2.contourArea(contour)
                solidity = area / hull_area if hull_area > 0 else 0

                if solidity > 0.5:
                    center_x = x + cw // 2
                    center_y = y + ch // 2
                    fiducial_candidates.append(
                        (center_x, center_y, bbox_area, solidity)
                    )

        print("Candidates:", fiducial_candidates)
        # Return all candidates that pass the initial filters
        # The matching logic will identify which is which
        return fiducial_candidates

    def _select_corner_fiducials(self, candidates: list, img_w: int, img_h: int) -> list:
        """
        Select the true corner fiducial for each of the 4 outer page margins.
        Restricts candidate search to outer 20% margin zones to prevent false
        positives from interior MCQ bubbles or timing tracks.
        """
        margin_x = 0.20 * img_w
        margin_y = 0.20 * img_h

        corners = {
            "top_left": [],
            "top_right": [],
            "bottom_left": [],
            "bottom_right": [],
        }

        for c in candidates:
            x, y = c[0], c[1]
            if x <= margin_x and y <= margin_y:
                corners["top_left"].append(c)
            elif x >= img_w - margin_x and y <= margin_y:
                corners["top_right"].append(c)
            elif x <= margin_x and y >= img_h - margin_y:
                corners["bottom_left"].append(c)
            elif x >= img_w - margin_x and y >= img_h - margin_y:
                corners["bottom_right"].append(c)

        # Select the candidate closest to each physical page corner
        selected = {}
        if corners["top_left"]:
            best_tl = min(corners["top_left"], key=lambda c: (c[0]**2 + c[1]**2))
            selected["top_left"] = (best_tl[0], best_tl[1])
            
        if corners["top_right"]:
            best_tr = min(corners["top_right"], key=lambda c: ((img_w - c[0])**2 + c[1]**2))
            selected["top_right"] = (best_tr[0], best_tr[1])

        if corners["bottom_left"]:
            best_bl = min(corners["bottom_left"], key=lambda c: (c[0]**2 + (img_h - c[1])**2))
            selected["bottom_left"] = (best_bl[0], best_bl[1])

        if corners["bottom_right"]:
            best_br = min(corners["bottom_right"], key=lambda c: ((img_w - c[0])**2 + (img_h - c[1])**2))
            selected["bottom_right"] = (best_br[0], best_br[1])

        # If exactly 3 corners are found, reconstruct the missing 4th corner
        if len(selected) == 3:
            if "top_left" not in selected:
                tr = selected["top_right"]
                bl = selected["bottom_left"]
                br = selected["bottom_right"]
                selected["top_left"] = (tr[0] + bl[0] - br[0], tr[1] + bl[1] - br[1])
                logger.info("Reconstructed missing top_left fiducial")
            elif "top_right" not in selected:
                tl = selected["top_left"]
                bl = selected["bottom_left"]
                br = selected["bottom_right"]
                selected["top_right"] = (tl[0] + br[0] - bl[0], tl[1] + br[1] - bl[1])
                logger.info("Reconstructed missing top_right fiducial")
            elif "bottom_left" not in selected:
                tl = selected["top_left"]
                tr = selected["top_right"]
                br = selected["bottom_right"]
                selected["bottom_left"] = (tl[0] + br[0] - tr[0], tl[1] + br[1] - tr[1])
                logger.info("Reconstructed missing bottom_left fiducial")
            elif "bottom_right" not in selected:
                tl = selected["top_left"]
                tr = selected["top_right"]
                bl = selected["bottom_left"]
                selected["bottom_right"] = (tr[0] + bl[0] - tl[0], tr[1] + bl[1] - tl[1])
                logger.info("Reconstructed missing bottom_right fiducial")

        order = ["top_left", "top_right", "bottom_left", "bottom_right"]
        return [selected[name] for name in order if name in selected]

    def _match_fiducials(
        self, detected: list, template_fiducials: list, dpi: int, img_w: int = None, img_h: int = None
    ) -> tuple:
        """
        Two-pass matching algorithm:
        1. Find 4 corner anchors to build a rough homography.
        2. Project all expected fiducials (including timing marks) to image space.
        3. Snap to nearest detected candidate.
        """
        if not detected:
            return np.float32([]), np.float32([])

        # 1. Identify corners from detected candidates
        if img_w is None or img_h is None:
            # Fallback if dimensions not passed
            img_w = max([c[0] for c in detected] + [1000])
            img_h = max([c[1] for c in detected] + [1000])
            
        detected_corners = self._select_corner_fiducials(detected, img_w, img_h)
        
        # 2. Get corresponding template corners (assumed to be the first 4 or type='nested_square')
        template_corners = [f for f in template_fiducials if (f if isinstance(f, dict) else f.__dict__).get("type") in ("nested_square", "square")][:4]
        if len(template_corners) < 4:
            template_corners = template_fiducials[:4]
            
        dst_corners = []
        for f in template_corners:
            f_dict = f if isinstance(f, dict) else f.__dict__
            cx = f_dict.get("x_mm", 0) + f_dict.get("width_mm", 8) / 2.0
            cy = f_dict.get("y_mm", 0) + f_dict.get("height_mm", 8) / 2.0
            dst_corners.append([self._mm_to_px(cx, dpi), self._mm_to_px(cy, dpi)])
            
        src_corners = np.float32([list(c[:2]) for c in detected_corners])
        dst_corners = np.float32(dst_corners)
        
        if len(src_corners) < 3 or len(dst_corners) < 3:
            # Fallback to naive linear zip
            return np.float32([list(d[:2]) for d in detected]), np.float32(dst_corners[:len(detected)])
            
        # 3. Compute rough homography
        H_rough, _ = cv2.findHomography(dst_corners, src_corners, cv2.RANSAC, 5.0)
        if H_rough is None:
            return src_corners, dst_corners
            
        # 4. Project all template fiducials to find closest detected
        matched_src = []
        matched_dst = []
        
        detected_points = np.array([list(c[:2]) for c in detected])
        
        for f in template_fiducials:
            f_dict = f if isinstance(f, dict) else f.__dict__
            cx = f_dict.get("x_mm", 0) + f_dict.get("width_mm", 8) / 2.0
            cy = f_dict.get("y_mm", 0) + f_dict.get("height_mm", 8) / 2.0
            ideal_x = self._mm_to_px(cx, dpi)
            ideal_y = self._mm_to_px(cy, dpi)
            
            # Project ideal point to scanned image space
            pt = np.array([[[ideal_x, ideal_y]]], dtype=np.float32)
            proj_pt = cv2.perspectiveTransform(pt, H_rough)[0][0]
            
            # Find closest detected point
            dists = np.linalg.norm(detected_points - proj_pt, axis=1)
            min_idx = np.argmin(dists)
            if dists[min_idx] < 80.0:  # Within ~80 pixels tolerance
                matched_src.append(detected_points[min_idx])
                matched_dst.append([ideal_x, ideal_y])
                
        logger.debug("Matched %d fiducial marks out of %d expected", len(matched_src), len(template_fiducials))
        return np.float32(matched_src), np.float32(matched_dst)

    def _auto_corner_mapping(self, detected: list, image_shape: tuple) -> tuple:
        """
        Fallback: map detected fiducials to ideal corner positions.
        Used when no template is provided.
        """
        h, w = image_shape[:2]
        margin = 50  # Expected margin from edge

        src_points = np.float32(detected[:4])

        # Sort: top-left, top-right, bottom-left, bottom-right
        src_sorted = self._sort_corners(src_points)

        dst_points = np.float32([
            [margin, margin],
            [w - margin, margin],
            [margin, h - margin],
            [w - margin, h - margin],
        ])

        return src_sorted, dst_points

    def _sort_corners(self, points: np.ndarray) -> np.ndarray:
        """Sort 4 points into: top-left, top-right, bottom-left, bottom-right."""
        # Sort by y first (top vs bottom)
        sorted_by_y = points[np.argsort(points[:, 1])]
        top_two = sorted_by_y[:2]
        bottom_two = sorted_by_y[2:]

        # Sort each pair by x (left vs right)
        top_sorted = top_two[np.argsort(top_two[:, 0])]
        bottom_sorted = bottom_two[np.argsort(bottom_two[:, 0])]

        return np.float32([
            top_sorted[0], top_sorted[1],
            bottom_sorted[0], bottom_sorted[1]
        ])

    def _calculate_confidence(
        self, detected: list, template_fiducials: list, homography: np.ndarray
    ) -> float:
        """
        Calculate alignment confidence score (0.0 to 1.0).

        Based on:
        - Number of fiducials detected vs expected
        - Homography matrix quality (determinant close to 1)
        """
        expected = len(template_fiducials) if template_fiducials else 4
        detection_ratio = len(detected) / max(expected, 1)

        # Check homography quality
        det = np.linalg.det(homography[:2, :2])
        det_quality = 1.0 - min(abs(det - 1.0), 1.0)

        # Weighted confidence
        confidence = (detection_ratio * 0.6) + (det_quality * 0.4)
        return round(min(max(confidence, 0.0), 1.0), 4)

    def _extract_rotation(self, homography: np.ndarray) -> float:
        """Extract rotation angle in degrees from the homography matrix."""
        angle_rad = np.arctan2(homography[1, 0], homography[0, 0])
        return round(np.degrees(angle_rad), 2)
