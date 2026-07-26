import hashlib
from typing import List

from core.contracts import (
    TemplateContract, FiducialMark, RegionContract, 
    MCQQuestion, MCQChoice, EssayRegion
)

class TemplateBuilderService:
    """
    Dynamic Layout Engine that generates a geometric exam paper template
    based on the number of questions, producing a strict Template Manifest.
    """
    
    def __init__(self, paper_width_mm: float = 210.0, paper_height_mm: float = 297.0):
        self.paper_width_mm = paper_width_mm
        self.paper_height_mm = paper_height_mm
        self.fiducial_margin_mm = 10.0
        
    def _generate_fiducials(self) -> List[FiducialMark]:
        """Generates the 4 corner nested fiducial marks."""
        size = 8.0
        return [
            FiducialMark(id="TL", x_mm=self.fiducial_margin_mm, y_mm=self.fiducial_margin_mm, width_mm=size, height_mm=size, type="nested_square"),
            FiducialMark(id="TR", x_mm=self.paper_width_mm - self.fiducial_margin_mm - size, y_mm=self.fiducial_margin_mm, width_mm=size, height_mm=size, type="nested_square"),
            FiducialMark(id="BL", x_mm=self.fiducial_margin_mm, y_mm=self.paper_height_mm - self.fiducial_margin_mm - size, width_mm=size, height_mm=size, type="nested_square"),
            FiducialMark(id="BR", x_mm=self.paper_width_mm - self.fiducial_margin_mm - size, y_mm=self.paper_height_mm - self.fiducial_margin_mm - size, width_mm=size, height_mm=size, type="nested_square"),
        ]

    def _generate_barcode_region(self) -> RegionContract:
        """Barcode region at the top center."""
        return RegionContract(
            dx_mm=140.0, dy_mm=40.0, width_mm=30.0, height_mm=30.0, reference_frame="absolute"
        )
        
    def _create_bubble_zones(self, center_dx: float, center_dy: float) -> tuple[RegionContract, RegionContract, RegionContract]:
        """Creates the 3 geometric zones for a single bubble."""
        r_base = 1.65
        r_safe = 1.2
        r_expanded = 2.4

        return (
            RegionContract(dx_mm=center_dx - r_base, dy_mm=center_dy - r_base, width_mm=r_base*2, height_mm=r_base*2),
            RegionContract(dx_mm=center_dx - r_safe, dy_mm=center_dy - r_safe, width_mm=r_safe*2, height_mm=r_safe*2),
            RegionContract(dx_mm=center_dx - r_expanded, dy_mm=center_dy - r_expanded, width_mm=r_expanded*2, height_mm=r_expanded*2)
        )

    def generate_mcq_layout(self, num_questions: int, choices_count: int = 4) -> List[MCQQuestion]:
        """Dynamically layouts MCQ questions in columns according to CAD grid specs."""
        questions = []
        max_rows_per_col = 10
        
        if num_questions > 20:
            col_start_x = [16.0, 80.0, 144.0]
            start_dy = 110.0
            bubble_spacing = 7.5
            row_spacing = 7.5
        else:
            col_start_x = [35.0, 125.0]
            start_dy = 122.0
            bubble_spacing = 8.0
            row_spacing = 7.8

        for i in range(num_questions):
            col = i // max_rows_per_col
            row = i % max_rows_per_col

            base_x = col_start_x[col] if col < len(col_start_x) else col_start_x[-1] + (col - len(col_start_x) + 1) * 60.0
            q_dy = start_dy + (row * row_spacing)

            choices = []
            for c_idx in range(choices_count):
                choice_label = chr(65 + c_idx)  # 'A', 'B', 'C', 'D'
                center_dx = self.fiducial_margin_mm + base_x + (c_idx * bubble_spacing) + 2.0
                center_dy = self.fiducial_margin_mm + q_dy + 2.0

                bubble_region, safe_region, expanded_region = self._create_bubble_zones(center_dx, center_dy)

                choices.append(MCQChoice(
                    bubble_id=f"Q{i+1}_{choice_label}",
                    choice=choice_label,
                    bubble_region=bubble_region,
                    safe_region=safe_region,
                    expanded_region=expanded_region
                ))

            questions.append(MCQQuestion(question_id=i+1, choices=choices))

        return questions

    def generate_essay_layout(self, start_q: int = 21, count: int = 1) -> List[EssayRegion]:
        """Generates bounding regions for essay/handwriting questions."""
        essays = []
        for i in range(count):
            essays.append(EssayRegion(
                question_id=start_q + i,
                region=RegionContract(
                    dx_mm=5.0,
                    dy_mm=208.0 + (i * 60.0),
                    width_mm=180.0,
                    height_mm=57.0,
                    reference_frame="fiducial_space"
                )
            ))
        return essays

    def _generate_timing_marks(self) -> List[FiducialMark]:
        """Generates timing marks along the left edge for robust alignment."""
        marks = []
        start_y = 40.0
        spacing = 15.0
        count = 16
        for i in range(count):
            marks.append(FiducialMark(
                id=f"TM_L_{i+1}",
                x_mm=self.fiducial_margin_mm / 2.0,
                y_mm=start_y + (i * spacing),
                width_mm=4.0,
                height_mm=2.0,
                type="timing_mark"
            ))
        return marks

    def build_template(self, template_id: str, num_mcq: int, choices_count: int = 4, include_essay: bool = True) -> TemplateContract:
        """Builds the full Template Manifest and exports it."""
        fiducials = self._generate_fiducials() + self._generate_timing_marks()
        barcode = self._generate_barcode_region()
        mcqs = self.generate_mcq_layout(num_mcq, choices_count)
        essays = self.generate_essay_layout(start_q=num_mcq + 1, count=1) if include_essay else []
        
        template = TemplateContract(
            template_id=template_id,
            version="1.0.3",
            expected_scan_dpi=300,
            paper_size="A4",
            alignment_strategy="homography",
            fiducial_marks=fiducials,
            barcode_region=barcode,
            mcq_questions=mcqs,
            essay_regions=essays
        )
        
        # Calculate SHA-256 Hash to prevent tampering
        template_json = template.model_dump_json(exclude={"template_hash"}, indent=2)
        template.template_hash = hashlib.sha256(template_json.encode('utf-8')).hexdigest()
        
        # Export the manifest to disk
        import os
        import json
        manifest_dir = os.path.join(os.path.dirname(__file__), "../../media/templates")
        os.makedirs(manifest_dir, exist_ok=True)
        manifest_path = os.path.join(manifest_dir, f"{template_id}_manifest.json")
        with open(manifest_path, 'w', encoding='utf-8') as f:
            f.write(template.model_dump_json(indent=2))
        
        return template

    def generate_medical_mcq_layout(self, num_questions: int = 100, choices_count: int = 4) -> List[MCQQuestion]:
        """Dynamically layouts MCQ questions in 4 columns of 25 for medical template."""
        questions = []
        max_rows_per_col = 25
        
        # Columns start positions (in mm) from left fiducial margin (10mm)
        col_start_x = [7.0, 55.0, 103.0, 151.0]
        start_dy = 95.0 # Start a bit higher since there are 25 rows
        bubble_spacing = 7.0
        row_spacing = 7.0
        
        for i in range(num_questions):
            col = i // max_rows_per_col
            row = i % max_rows_per_col

            base_x = col_start_x[col] if col < len(col_start_x) else col_start_x[-1] + (col - len(col_start_x) + 1) * 48.0
            q_dy = start_dy + (row * row_spacing)

            choices = []
            for c_idx in range(choices_count):
                choice_label = chr(65 + c_idx)  # 'A', 'B', 'C', 'D'
                center_dx = self.fiducial_margin_mm + base_x + (c_idx * bubble_spacing) + 2.0
                center_dy = self.fiducial_margin_mm + q_dy + 2.0

                bubble_region, safe_region, expanded_region = self._create_bubble_zones(center_dx, center_dy)

                choices.append(MCQChoice(
                    bubble_id=f"Q{i+1}_{choice_label}",
                    choice=choice_label,
                    bubble_region=bubble_region,
                    safe_region=safe_region,
                    expanded_region=expanded_region
                ))

            questions.append(MCQQuestion(question_id=i+1, choices=choices))

        return questions

    def build_medical_template(self, template_id: str) -> TemplateContract:
        """Builds the Medical Template Manifest and exports it."""
        import hashlib
        fiducials = self._generate_fiducials() + self._generate_timing_marks()
        barcode = self._generate_barcode_region()
        mcqs = self.generate_medical_mcq_layout(100, 4)
        
        template = TemplateContract(
            template_id=template_id,
            version="1.0.0",
            expected_scan_dpi=300,
            paper_size="A4",
            alignment_strategy="homography",
            fiducial_marks=fiducials,
            barcode_region=barcode,
            mcq_questions=mcqs,
            essay_regions=[]
        )
        
        # Calculate SHA-256 Hash to prevent tampering
        template_json = template.model_dump_json(exclude={"template_hash"}, indent=2)
        template.template_hash = hashlib.sha256(template_json.encode('utf-8')).hexdigest()
        
        # Export the manifest to disk
        import os
        import json
        manifest_dir = os.path.join(os.path.dirname(__file__), "../../media/templates")
        os.makedirs(manifest_dir, exist_ok=True)
        manifest_path = os.path.join(manifest_dir, f"{template_id}_manifest.json")
        with open(manifest_path, 'w', encoding='utf-8') as f:
            f.write(template.model_dump_json(indent=2))
        
        return template

    def generate_multigraphics_mcq_layout(self, num_questions: int = 180, choices_count: int = 4) -> List[MCQQuestion]:
        """
        Dynamically layouts MCQ questions for the Yemen Academic Multigraphics Template:
        - 180 Questions total
        - 4 Columns of 45 rows each
        - Right-to-Left (RTL) Column order:
            Col 1 (Q1 - Q45): x_offset = 155.0 mm
            Col 2 (Q46 - Q90): x_offset = 106.0 mm
            Col 3 (Q91 - Q135): x_offset = 57.0 mm
            Col 4 (Q136 - Q180): x_offset = 8.0 mm
        - Bubbles 1, 2, 3, 4 flow from Right to Left:
            Option 1: x_offset + 36.0 mm
            Option 2: x_offset + 25.5 mm
            Option 3: x_offset + 15.0 mm
            Option 4: x_offset + 4.5 mm
        """
        questions = []
        max_rows_per_col = 45
        col_start_x = [155.0, 106.0, 57.0, 8.0]
        start_y = 89.0 + 4.5
        row_spacing = 4.1
        bubble_offsets = [36.0, 25.5, 15.0, 4.5]

        for i in range(num_questions):
            col = i // max_rows_per_col
            row = i % max_rows_per_col

            base_x = col_start_x[col]
            center_dy = start_y + (row * row_spacing) + 2.5

            choices = []
            for c_idx in range(choices_count):
                choice_label = str(c_idx + 1)
                center_dx = base_x + bubble_offsets[c_idx]

                bubble_region, safe_region, expanded_region = self._create_bubble_zones(center_dx, center_dy)

                choices.append(MCQChoice(
                    bubble_id=f"Q{i+1}_{choice_label}",
                    choice=choice_label,
                    bubble_region=bubble_region,
                    safe_region=safe_region,
                    expanded_region=expanded_region
                ))

            questions.append(MCQQuestion(question_id=i+1, choices=choices))

        return questions

    def build_multigraphics_yemen_template(self, template_id: str = "OMR_YEMEN_180") -> TemplateContract:
        """Builds the 180 MCQ Yemen Academic Template Manifest and exports it."""
        import hashlib
        import os
        import json

        fiducials = self._generate_fiducials() + self._generate_timing_marks()
        barcode = RegionContract(dx_mm=9.0, dy_mm=46.5, width_mm=32.0, height_mm=39.5, reference_frame="absolute")
        mcqs = self.generate_multigraphics_mcq_layout(180, 4)
        
        template = TemplateContract(
            template_id=template_id,
            version="1.0.0",
            expected_scan_dpi=300,
            paper_size="A4",
            alignment_strategy="homography",
            fiducial_marks=fiducials,
            barcode_region=barcode,
            mcq_questions=mcqs,
            essay_regions=[]
        )
        
        template_json = template.model_dump_json(exclude={"template_hash"}, indent=2)
        template.template_hash = hashlib.sha256(template_json.encode('utf-8')).hexdigest()
        
        manifest_dir = os.path.join(os.path.dirname(__file__), "../../media/templates")
        os.makedirs(manifest_dir, exist_ok=True)
        manifest_path = os.path.join(manifest_dir, f"{template_id}_manifest.json")
        with open(manifest_path, 'w', encoding='utf-8') as f:
            f.write(template.model_dump_json(indent=2))
        
        return template


