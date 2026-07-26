"""
Paper Generator Engine — Newton Heisenberg Academy Ultra-High-Precision OMR Sheet Generator.

Generates print-ready professional academic OMR answer sheets matching the official
Newton Heisenberg Academy standard:
  1. Solid Corner Fiducial Marks — 4 precision corner anchor rectangles
  2. Academy Header & Emblem Logo — Official institution title and badge
  3. Shading Matrices — Roll No. (8 digits x 10 rows) + Test ID (3 digits x 10 rows)
  4. Student Information Block — Name, Batch, Mobile No, Test Date
  5. Signatures & Instructions Panel — Candidate Sign, Invigilator Sign, Rules & Method Legend
  6. 90-Question MCQ Grid — 6 parallel vertical columns x 15 rows with A B C D headers
  7. Relative Coordinate Map — JSON manifest with fiducial_space coordinates and confidence zones
"""

import json
import logging
import math
import os
import uuid
from io import BytesIO

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.templates_engine")

# ── Paper dimensions (A4 at 300 DPI) ──
MM_TO_PT = 72 / 25.4  # 1mm = 2.83464567 points
A4_WIDTH_MM = 210.0
A4_HEIGHT_MM = 297.0

# ── Fiducial Marks ──
FIDUCIAL_SIZE_MM = 7.0
FIDUCIAL_MARGIN_MM = 6.0

# ── Bubble Configuration ──
BUBBLE_RADIUS_MM = 1.75      # 3.5mm diameter
BUBBLE_SPACING_MM = 5.2     # center-to-center spacing
CHOICES = ['A', 'B', 'C', 'D']


class PaperGeneratorEngine(BaseEngine):
    """
    Generates print-ready professional Newton Heisenberg Academy OMR papers.
    All bubble and region coordinates are mapped relative to corner fiducials.
    """

    @property
    def engine_name(self) -> str:
        return "paper_generator"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas as rl_canvas
            from reportlab.lib import colors
        except ImportError:
            return EngineResult(
                engine_name=self.engine_name,
                status="error",
                errors=["reportlab not installed: pip install reportlab"],
            )

        # Parameters
        institution_title = input_data.get("institution_title", "NEWTON HEISENBERG ACADEMY")
        institution_subtitle = input_data.get("institution_subtitle", "PVT.LTD.")
        logo_text = input_data.get("logo_text", "NEWTON CLASSES JEE")
        logo_tagline = input_data.get("logo_tagline", "Believe in Excellence")

        student_name = input_data.get("student_name", "")
        batch_name = input_data.get("batch_name", "")
        mobile_no = input_data.get("mobile_no", "")
        test_date = input_data.get("test_date", "")

        student_number = input_data.get("student_number", "12345678")
        test_id_str = input_data.get("test_id", "101")
        exam_version = input_data.get("exam_version", "A")

        mcq_count = int(input_data.get("mcq_count", 90))
        choices_count = int(input_data.get("choices_count", 4))
        output_dir = input_data.get("output_dir", "/tmp")

        choices = CHOICES[:choices_count]
        paper_id = uuid.uuid4().hex[:12]

        coord_map = {
            "paper_id": paper_id,
            "template_name": "Newton Heisenberg Academy OMR",
            "paper_size": {"width_mm": A4_WIDTH_MM, "height_mm": A4_HEIGHT_MM},
            "expected_scan_dpi": 300,
            "exam_version": exam_version,
            "fiducial_marks": [],
            "roll_no_matrix": {},
            "test_id_matrix": {},
            "mcq_questions": [],
            "timing_tracks": [],
        }

        fiducials = self._calculate_fiducials()
        coord_map["fiducial_marks"] = fiducials

        pdf_filename = f"newton_omr_{paper_id}.pdf"
        pdf_path = os.path.join(output_dir, pdf_filename)
        os.makedirs(output_dir, exist_ok=True)

        c = rl_canvas.Canvas(pdf_path, pagesize=A4)

        # 1. Outer Border & Fiducial Corner Marks
        self._draw_outer_frame_and_fiducials(c, fiducials)

        # 2. Top Header (Academy Name & Logo Emblem)
        self._draw_academy_header(c, institution_title, institution_subtitle, logo_text, logo_tagline)

        # 3. Student Identification & Instructions Block
        roll_map, test_map = self._draw_student_identification_panel(
            c, student_number, test_id_str, student_name, batch_name, mobile_no, test_date
        )
        coord_map["roll_no_matrix"] = roll_map
        coord_map["test_id_matrix"] = test_map

        # 4. 90-Question MCQ Grid (6 Columns x 15 Rows)
        timing_tracks, mcq_coords = self._draw_90_mcq_grid(c, mcq_count, choices)
        coord_map["timing_tracks"] = timing_tracks
        coord_map["mcq_questions"] = mcq_coords

        c.save()

        # Save template JSON manifest
        json_filename = f"template_newton_{paper_id}.json"
        json_path = os.path.join(output_dir, json_filename)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(coord_map, f, ensure_ascii=False, indent=2)

        logger.info("Generated Newton Academic OMR Paper: %s → %s", paper_id, pdf_path)

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=1.0,
            data={
                "paper_id": paper_id,
                "pdf_path": pdf_path,
                "template_json_path": json_path,
                "coordinate_map": coord_map,
                "mcq_count": mcq_count,
                "exam_version": exam_version,
            },
            provider_used="reportlab_newton_academic",
        )

    def _calculate_fiducials(self) -> list:
        s = FIDUCIAL_SIZE_MM
        m = FIDUCIAL_MARGIN_MM
        return [
            {"id": "TL", "corner": "top_left", "x_mm": m, "y_mm": m, "width_mm": s, "height_mm": s},
            {"id": "TR", "corner": "top_right", "x_mm": A4_WIDTH_MM - m - s, "y_mm": m, "width_mm": s, "height_mm": s},
            {"id": "BL", "corner": "bottom_left", "x_mm": m, "y_mm": A4_HEIGHT_MM - m - s, "width_mm": s, "height_mm": s},
            {"id": "BR", "corner": "bottom_right", "x_mm": A4_WIDTH_MM - m - s, "y_mm": A4_HEIGHT_MM - m - s, "width_mm": s, "height_mm": s},
        ]

    def _top_to_pdf_y(self, y_mm: float, height_mm: float = 0.0) -> float:
        """Convert top-left origin y_mm to ReportLab PDF bottom-left origin pt."""
        return (A4_HEIGHT_MM - y_mm - height_mm) * MM_TO_PT

    def _draw_outer_frame_and_fiducials(self, canvas, fiducials: list):
        """Draw solid corner fiducials, outer corner bars, and outer border lines."""
        canvas.setFillColorRGB(0, 0, 0)
        
        # 1. Edge Corner Alignment Bars (as seen on official Newton sheets)
        bar_w = 20.0 * MM_TO_PT
        bar_h = 5.0 * MM_TO_PT
        page_w = A4_WIDTH_MM * MM_TO_PT
        page_h = A4_HEIGHT_MM * MM_TO_PT

        # Top-Left & Top-Right edge bars
        canvas.rect(0, page_h - bar_h, bar_w, bar_h, fill=1, stroke=0)
        canvas.rect(page_w - bar_w, page_h - bar_h, bar_w, bar_h, fill=1, stroke=0)
        # Bottom-Left & Bottom-Right edge bars
        canvas.rect(0, 0, bar_w, bar_h, fill=1, stroke=0)
        canvas.rect(page_w - bar_w, 0, bar_w, bar_h, fill=1, stroke=0)

        # 2. Precision Corner Fiducial Rectangles (at 6mm margins)
        for f in fiducials:
            x = f["x_mm"] * MM_TO_PT
            y = self._top_to_pdf_y(f["y_mm"], f["height_mm"])
            w = f["width_mm"] * MM_TO_PT
            h = f["height_mm"] * MM_TO_PT
            canvas.rect(x, y, w, h, fill=1, stroke=0)

        # Outer framing border lines connecting inner margins (10mm margins)
        frame_x = 10.0 * MM_TO_PT
        frame_y = self._top_to_pdf_y(10.0, 277.0)
        frame_w = 190.0 * MM_TO_PT
        frame_h = 277.0 * MM_TO_PT
        canvas.setStrokeColorRGB(0, 0, 0)
        canvas.setLineWidth(1.0)
        canvas.rect(frame_x, frame_y, frame_w, frame_h, fill=0, stroke=1)

    def _draw_academy_header(self, canvas, title: str, subtitle: str, logo_text: str, logo_tagline: str):
        """Draw Top Academy Title and Logo Badge Box."""
        header_y = 10.0
        header_h = 26.0

        # Header Box Frame
        canvas.setStrokeColorRGB(0, 0, 0)
        canvas.setLineWidth(1.0)
        canvas.rect(10 * MM_TO_PT, self._top_to_pdf_y(header_y, header_h), 190 * MM_TO_PT, header_h * MM_TO_PT, fill=0, stroke=1)

        # Center Title
        canvas.setFont("Helvetica-Bold", 10)
        canvas.setFillColorRGB(0, 0, 0)
        canvas.drawCentredString(95 * MM_TO_PT, self._top_to_pdf_y(header_y + 6.0), "NEWTON")

        canvas.setFont("Helvetica-Bold", 17)
        canvas.drawCentredString(95 * MM_TO_PT, self._top_to_pdf_y(header_y + 14.5), title)

        canvas.setFont("Helvetica-Bold", 12)
        canvas.drawCentredString(95 * MM_TO_PT, self._top_to_pdf_y(header_y + 21.0), subtitle)

        # Right Side Logo Box Divider Line
        logo_x = 155.0
        logo_w = 45.0
        canvas.line(logo_x * MM_TO_PT, self._top_to_pdf_y(header_y, header_h), logo_x * MM_TO_PT, self._top_to_pdf_y(header_y))

        # Logo Emblem Drawing (Double Circle Badge)
        center_x = (logo_x + logo_w / 2) * MM_TO_PT
        center_y = self._top_to_pdf_y(header_y + 13.0)

        canvas.setStrokeColorRGB(0.8, 0, 0)
        canvas.setLineWidth(1.2)
        canvas.circle(center_x, center_y, 11 * MM_TO_PT, fill=0, stroke=1)
        canvas.setLineWidth(0.5)
        canvas.circle(center_x, center_y, 9.8 * MM_TO_PT, fill=0, stroke=1)

        canvas.setFont("Helvetica-Bold", 6.0)
        canvas.setFillColorRGB(0.8, 0, 0)
        canvas.drawCentredString(center_x, center_y + 5.5, logo_text)
        canvas.setFont("Helvetica-Bold", 4.8)
        canvas.drawCentredString(center_x, center_y + 0.5, "★ JEE ★")
        canvas.setFont("Helvetica-Bold", 4.0)
        canvas.drawCentredString(center_x, center_y - 5.5, logo_tagline)

    def _draw_student_identification_panel(self, canvas, roll_no: str, test_id: str, name: str, batch: str, mobile: str, test_date: str) -> tuple:
        """
        Draw Student Roll No shading matrix, Test ID matrix, Name fields, Signatures box, and Instructions box.
        """
        panel_y = 36.0
        panel_h = 66.0

        # Outer Panel Box
        canvas.setStrokeColorRGB(0, 0, 0)
        canvas.setLineWidth(1.0)
        canvas.rect(10 * MM_TO_PT, self._top_to_pdf_y(panel_y, panel_h), 190 * MM_TO_PT, panel_h * MM_TO_PT, fill=0, stroke=1)

        # Dividers
        # Vertical divider between matrices and right info section
        canvas.line(105 * MM_TO_PT, self._top_to_pdf_y(panel_y, panel_h), 105 * MM_TO_PT, self._top_to_pdf_y(panel_y))

        # ── 1. ROLL NO Matrix (8 columns) ──
        roll_map = self._draw_shading_matrix(
            canvas, title="ROLL NO.", x_mm=10.0, y_mm=panel_y, width_mm=68.0, height_mm=panel_h, num_cols=8, value_str=roll_no
        )

        # ── 2. TEST ID Matrix (3 columns) ──
        test_map = self._draw_shading_matrix(
            canvas, title="TEST ID", x_mm=78.0, y_mm=panel_y, width_mm=27.0, height_mm=panel_h, num_cols=3, value_str=test_id
        )

        # ── 3. Right Side: Student Info + Signatures + Instructions ──
        info_x = 105.0
        info_w = 95.0

        # Horizontal divider inside right section (separating Name block from Signs/Instructions)
        info_split_y = panel_y + 18.0
        canvas.line(info_x * MM_TO_PT, self._top_to_pdf_y(info_split_y), (info_x + info_w) * MM_TO_PT, self._top_to_pdf_y(info_split_y))

        # Text fields
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColorRGB(0, 0, 0)

        canvas.drawString((info_x + 2) * MM_TO_PT, self._top_to_pdf_y(panel_y + 5.0), f"Name :  {name}")
        canvas.setStrokeColorRGB(0.5, 0.5, 0.5)
        canvas.setLineWidth(0.5)
        canvas.line((info_x + 13) * MM_TO_PT, self._top_to_pdf_y(panel_y + 5.5), (info_x + info_w - 2) * MM_TO_PT, self._top_to_pdf_y(panel_y + 5.5))

        canvas.drawString((info_x + 2) * MM_TO_PT, self._top_to_pdf_y(panel_y + 10.5), f"Batch :  {batch}")
        canvas.line((info_x + 13) * MM_TO_PT, self._top_to_pdf_y(panel_y + 11.0), (info_x + info_w - 2) * MM_TO_PT, self._top_to_pdf_y(panel_y + 11.0))

        canvas.drawString((info_x + 2) * MM_TO_PT, self._top_to_pdf_y(panel_y + 16.0), f"Mobile No. : {mobile}")
        canvas.drawString((info_x + 55) * MM_TO_PT, self._top_to_pdf_y(panel_y + 16.0), f"Test Date : {test_date}")

        # ── Sub-split: Signatures Box vs Instructions Box ──
        sign_w = 34.0
        instr_x = info_x + sign_w
        canvas.line(instr_x * MM_TO_PT, self._top_to_pdf_y(info_split_y, panel_h - 18.0), instr_x * MM_TO_PT, self._top_to_pdf_y(info_split_y))

        # Signatures Box
        candidate_split_y = info_split_y + 24.0
        canvas.line(info_x * MM_TO_PT, self._top_to_pdf_y(candidate_split_y), instr_x * MM_TO_PT, self._top_to_pdf_y(candidate_split_y))

        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawString((info_x + 2) * MM_TO_PT, self._top_to_pdf_y(info_split_y + 4.0), "Candidate Sign")
        canvas.drawString((info_x + 2) * MM_TO_PT, self._top_to_pdf_y(candidate_split_y + 4.0), "Invigilator Sign")

        # Instructions Box
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawString((instr_x + 2) * MM_TO_PT, self._top_to_pdf_y(info_split_y + 4.0), "INSTRUCTIONS FOR FILLING THE SHEET")

        instructions = [
            "1. This sheet should not be folded or crushed.",
            "2. Use only blue/ black ball point pen to fill the circles.",
            "3. Use of pencil is strictly prohibited.",
            "4. Circles should be darkened completely and properly.",
            "5. Cutting and erasing on this sheet is not allowed.",
            "6. Do not use any stray marks on the sheet.",
            "7. Do not use marker or white fluid to hide the mark.",
        ]

        canvas.setFont("Helvetica", 5.2)
        for i, text in enumerate(instructions):
            canvas.drawString((instr_x + 2) * MM_TO_PT, self._top_to_pdf_y(info_split_y + 8.5 + i * 3.5), text)

        # Legend: Wrong vs Correct Method
        legend_y = info_split_y + 37.0
        canvas.setFont("Helvetica-Bold", 5.2)
        canvas.drawString((instr_x + 1.5) * MM_TO_PT, self._top_to_pdf_y(legend_y), "WRONG METHODS")

        # Wrong method circles (with cross, check, half fill)
        r = 1.2 * MM_TO_PT
        for idx, symbol in enumerate(["✖", "✔", "◐"]):
            cx = (instr_x + 24.5 + idx * 4.5) * MM_TO_PT
            cy = self._top_to_pdf_y(legend_y - 0.5)
            canvas.circle(cx, cy, r, fill=0, stroke=1)
            canvas.drawCentredString(cx, cy - 1.5, symbol)

        canvas.drawString((instr_x + 39) * MM_TO_PT, self._top_to_pdf_y(legend_y), "CORRECT METHOD")
        cx_cor = (instr_x + 57.5) * MM_TO_PT
        cy_cor = self._top_to_pdf_y(legend_y - 0.5)
        canvas.setFillColorRGB(0, 0, 0)
        canvas.circle(cx_cor, cy_cor, r, fill=1, stroke=1)

        return roll_map, test_map

    def _draw_shading_matrix(self, canvas, title: str, x_mm: float, y_mm: float, width_mm: float, height_mm: float, num_cols: int, value_str: str) -> dict:
        """
        Draw multi-column shading matrix (Title, Input boxes, 10 digit shading rows 1..9, 0).
        """
        # Outer vertical border line at right edge of matrix
        canvas.setStrokeColorRGB(0, 0, 0)
        canvas.setLineWidth(0.8)
        canvas.line((x_mm + width_mm) * MM_TO_PT, self._top_to_pdf_y(y_mm, height_mm), (x_mm + width_mm) * MM_TO_PT, self._top_to_pdf_y(y_mm))

        # Title header
        title_h = 5.0
        canvas.setFont("Helvetica-Bold", 7.5)
        canvas.drawCentredString((x_mm + width_mm / 2) * MM_TO_PT, self._top_to_pdf_y(y_mm + 3.8), title)
        canvas.line(x_mm * MM_TO_PT, self._top_to_pdf_y(y_mm + title_h), (x_mm + width_mm) * MM_TO_PT, self._top_to_pdf_y(y_mm + title_h))

        # Digit Input Boxes Row
        box_h = 6.0
        col_w = (width_mm - 6.0) / num_cols
        box_start_x = x_mm + 5.0

        for col_idx in range(num_cols):
            bx = box_start_x + col_idx * col_w
            canvas.rect(bx * MM_TO_PT, self._top_to_pdf_y(y_mm + title_h + 1.0, box_h), col_w * MM_TO_PT, box_h * MM_TO_PT, fill=0, stroke=1)
            # Input digit character if present
            if col_idx < len(value_str) and value_str[col_idx].isdigit():
                canvas.setFont("Helvetica-Bold", 8)
                canvas.drawCentredString((bx + col_w / 2) * MM_TO_PT, self._top_to_pdf_y(y_mm + title_h + 5.5), value_str[col_idx])

        canvas.line(x_mm * MM_TO_PT, self._top_to_pdf_y(y_mm + title_h + box_h + 2.0), (x_mm + width_mm) * MM_TO_PT, self._top_to_pdf_y(y_mm + title_h + box_h + 2.0))

        # 10 Shading Rows (Digits 1, 2, 3, 4, 5, 6, 7, 8, 9, 0)
        digits_order = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]
        row_h = (height_mm - title_h - box_h - 4.0) / 10
        r_pt = BUBBLE_RADIUS_MM * MM_TO_PT

        digits_map = []
        matrix_start_y = y_mm + title_h + box_h + 3.0

        for row_idx, digit in enumerate(digits_order):
            ry = matrix_start_y + row_idx * row_h
            # Row digit label on the left
            canvas.setFont("Helvetica-Bold", 7)
            canvas.drawCentredString((x_mm + 2.5) * MM_TO_PT, self._top_to_pdf_y(ry + 2.8), str(digit))

            for col_idx in range(num_cols):
                cx = box_start_x + col_idx * col_w + col_w / 2
                cy = ry + row_h / 2
                cx_pt = cx * MM_TO_PT
                cy_pt = self._top_to_pdf_y(cy)

                # Check if this digit is shaded for input value
                target_digit = int(value_str[col_idx]) if col_idx < len(value_str) and value_str[col_idx].isdigit() else -1
                is_shaded = (digit == target_digit)

                canvas.setStrokeColorRGB(0, 0, 0)
                canvas.setLineWidth(0.6)
                canvas.setFillColorRGB(0, 0, 0) if is_shaded else canvas.setFillColorRGB(1, 1, 1)
                canvas.circle(cx_pt, cy_pt, r_pt, fill=1 if is_shaded else 0, stroke=1)

                digits_map.append({
                    "column": col_idx,
                    "digit": digit,
                    "is_shaded": is_shaded,
                    "center_x_mm": round(cx, 2),
                    "center_y_mm": round(cy, 2),
                    "safe_region": {
                        "dx_mm": round(cx - BUBBLE_RADIUS_MM * 0.7, 2),
                        "dy_mm": round(cy - BUBBLE_RADIUS_MM * 0.7, 2),
                        "width_mm": round(BUBBLE_RADIUS_MM * 1.4, 2),
                        "height_mm": round(BUBBLE_RADIUS_MM * 1.4, 2),
                        "reference_frame": "fiducial_space"
                    }
                })

        return {"value": value_str, "digits": digits_map}

    def _draw_90_mcq_grid(self, canvas, mcq_count: int, choices: list) -> tuple:
        """
        Draw 6 parallel vertical columns x 15 rows MCQ grid (total 90 questions).
        Includes column headers (A B C D) and outer border frame.
        """
        grid_y = 104.0
        grid_h = 183.0

        # Outer Grid Border Box
        canvas.setStrokeColorRGB(0, 0, 0)
        canvas.setLineWidth(1.0)
        canvas.rect(10 * MM_TO_PT, self._top_to_pdf_y(grid_y, grid_h), 190 * MM_TO_PT, grid_h * MM_TO_PT, fill=0, stroke=1)

        num_cols = 6
        col_width_mm = 190.0 / num_cols
        rows_per_col = 15
        row_height_mm = (grid_h - 10.0) / rows_per_col

        questions = []
        timing_tracks = []
        r_pt = BUBBLE_RADIUS_MM * MM_TO_PT

        # Draw Column Headers & Vertical Column Lines
        for col_idx in range(num_cols):
            col_x = 10.0 + col_idx * col_width_mm

            # Draw vertical divider line between columns
            if col_idx > 0:
                canvas.setStrokeColorRGB(0.7, 0.7, 0.7)
                canvas.setLineWidth(0.5)
                canvas.line(col_x * MM_TO_PT, self._top_to_pdf_y(grid_y, grid_h), col_x * MM_TO_PT, self._top_to_pdf_y(grid_y))

            # Column Choice Header (A B C D)
            header_y = grid_y + 4.0
            canvas.setFont("Helvetica-Bold", 8)
            canvas.setFillColorRGB(0, 0, 0)

            bubble_start_x = col_x + 11.2
            bubble_spacing = 4.8
            for i, choice in enumerate(choices):
                cx = bubble_start_x + i * bubble_spacing
                canvas.drawCentredString(cx * MM_TO_PT, self._top_to_pdf_y(header_y), choice)

        # Draw Questions Rows
        for q_idx in range(mcq_count):
            col_idx = q_idx // rows_per_col
            row_idx = q_idx % rows_per_col

            if col_idx >= num_cols:
                break  # max 90 questions on single sheet

            col_x = 10.0 + col_idx * col_width_mm
            q_y = grid_y + 9.0 + row_idx * row_height_mm
            q_num = q_idx + 1

            # Question Number (Right-aligned at col_x + 6.8mm for clean gap)
            canvas.setFont("Helvetica-Bold", 8)
            canvas.setFillColorRGB(0, 0, 0)
            canvas.drawRightString((col_x + 6.8) * MM_TO_PT, self._top_to_pdf_y(q_y + 2.5), f"{q_num}")

            question_choices = []
            bubble_start_x = col_x + 11.2
            bubble_spacing = 4.8

            for i, choice in enumerate(choices):
                cx = bubble_start_x + i * bubble_spacing
                cy = q_y + 2.5
                cx_pt = cx * MM_TO_PT
                cy_pt = self._top_to_pdf_y(cy)

                # Draw circle bubble
                canvas.setStrokeColorRGB(0, 0, 0)
                canvas.setLineWidth(0.6)
                canvas.setFillColorRGB(1, 1, 1)
                canvas.circle(cx_pt, cy_pt, r_pt, fill=1, stroke=1)

                question_choices.append({
                    "bubble_id": f"Q{q_num}_{choice}",
                    "choice": choice,
                    "center_x_mm": round(cx, 2),
                    "center_y_mm": round(cy, 2),
                    "bubble_region": {
                        "dx_mm": round(cx - BUBBLE_RADIUS_MM, 2),
                        "dy_mm": round(cy - BUBBLE_RADIUS_MM, 2),
                        "width_mm": round(BUBBLE_RADIUS_MM * 2, 2),
                        "height_mm": round(BUBBLE_RADIUS_MM * 2, 2),
                        "reference_frame": "fiducial_space"
                    },
                    "safe_region": {
                        "dx_mm": round(cx - BUBBLE_RADIUS_MM * 0.7, 2),
                        "dy_mm": round(cy - BUBBLE_RADIUS_MM * 0.7, 2),
                        "width_mm": round(BUBBLE_RADIUS_MM * 1.4, 2),
                        "height_mm": round(BUBBLE_RADIUS_MM * 1.4, 2),
                        "reference_frame": "fiducial_space"
                    },
                    "expanded_region": {
                        "dx_mm": round(cx - BUBBLE_RADIUS_MM * 1.3, 2),
                        "dy_mm": round(cy - BUBBLE_RADIUS_MM * 1.3, 2),
                        "width_mm": round(BUBBLE_RADIUS_MM * 2.6, 2),
                        "height_mm": round(BUBBLE_RADIUS_MM * 2.6, 2),
                        "reference_frame": "fiducial_space"
                    }
                })

            questions.append({
                "question_id": q_num,
                "column": col_idx + 1,
                "row": row_idx + 1,
                "choices": question_choices,
            })

            # Track timing marks along left and right side of each question row
            if col_idx == 0:
                timing_tracks.append({
                    "row": row_idx,
                    "y_mm": round(q_y + 2.5, 2),
                    "left_x_mm": 6.0,
                    "right_x_mm": 197.0,
                    "width_mm": 3.0,
                    "height_mm": 1.8,
                })

        return timing_tracks, questions
