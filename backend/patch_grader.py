import re

file_path = '/home/mahdi/Desktop/01_Projects/project_compny/system_platform/backend/fill_and_grade_pasted_sheet.py'
with open(file_path, 'r') as f:
    content = f.read()

SCALE = 300 / 25.4

# New values based on the EXACT pixels from Pasted image.png
START_Y = 634 / SCALE
SPACING = 38.272727 / SCALE

# Pixels
q1_A, q1_B, q1_C, q1_D = 1952, 2030, 2110, 2188
q46_A, q46_B, q46_C, q46_D = 1374, 1452, 1530, 1610
q91_A, q91_B, q91_C, q91_D = 794, 874, 952, 1030
q136_A, q136_B, q136_C, q136_D = 218, 296, 376, 454

new_groups = f"""START_Y  = {START_Y:.3f}   # mm
SPACING  = {SPACING:.3f}   # mm
R_MM     = 1.75    # mm

COL_GROUPS = [
    (  1,  45, {{'A': {q1_A/SCALE:.3f}, 'B': {q1_B/SCALE:.3f}, 'C': {q1_C/SCALE:.3f}, 'D': {q1_D/SCALE:.3f}}}),
    ( 46,  90, {{'A': {q46_A/SCALE:.3f}, 'B': {q46_B/SCALE:.3f}, 'C': {q46_C/SCALE:.3f}, 'D': {q46_D/SCALE:.3f}}}),
    ( 91, 135, {{'A': {q91_A/SCALE:.3f}, 'B': {q91_B/SCALE:.3f}, 'C': {q91_C/SCALE:.3f}, 'D': {q91_D/SCALE:.3f}}}),
    (136, 180, {{'A': {q136_A/SCALE:.3f}, 'B': {q136_B/SCALE:.3f}, 'C': {q136_C/SCALE:.3f}, 'D': {q136_D/SCALE:.3f}}}),
]"""

# Replace the block
content = re.sub(
    r"START_Y\s*=\s*[\d\.]+\s*#.*?\n.*?\]",
    new_groups,
    content,
    flags=re.DOTALL
)

with open(file_path, 'w') as f:
    f.write(content)

print("Patched fill_and_grade_pasted_sheet.py with PERFECT coordinates.")
