import re

file_path = '/home/mahdi/Desktop/01_Projects/project_compny/system_platform/backend/fill_and_grade_pasted_sheet.py'

with open(file_path, 'r') as f:
    code = f.read()

SCALE = 300 / 25.4

START_Y = 96.00      # mm — مركز الصف الأول Q1 بالمليمتر القياسي
SPACING = 4.17937    # mm — المسافة الدقيقة جداً بالمليمتر

q1_A, q1_B, q1_C, q1_D = 1884.0, 1990.0, 2096.0, 2202.0
q46_A, q46_B, q46_C, q46_D = 1304.0, 1410.0, 1518.0, 1624.0
q91_A, q91_B, q91_C, q91_D = 726.0, 832.0, 938.0, 1044.0
q136_A, q136_B, q136_C, q136_D = 148.0, 254.0, 360.0, 464.0

new_groups = f"""START_Y  = {START_Y:.3f}   # mm — مركز الصف الأول Q1 (معاير بالمليمتر 96.00mm)
SPACING  = {SPACING:.5f}   # mm — المسافة بين الصفوف بالمليمتر
R_MM     = 1.75    # mm — نصف قطر الدائرة 1.75mm (قطر 3.5mm)

COL_GROUPS = [
    (  1,  45, {{'A': {q1_A/SCALE:.3f}, 'B': {q1_B/SCALE:.3f}, 'C': {q1_C/SCALE:.3f}, 'D': {q1_D/SCALE:.3f}}}),
    ( 46,  90, {{'A': {q46_A/SCALE:.3f}, 'B': {q46_B/SCALE:.3f}, 'C': {q46_C/SCALE:.3f}, 'D': {q46_D/SCALE:.3f}}}),
    ( 91, 135, {{'A': {q91_A/SCALE:.3f}, 'B': {q91_B/SCALE:.3f}, 'C': {q91_C/SCALE:.3f}, 'D': {q91_D/SCALE:.3f}}}),
    (136, 180, {{'A': {q136_A/SCALE:.3f}, 'B': {q136_B/SCALE:.3f}, 'C': {q136_C/SCALE:.3f}, 'D': {q136_D/SCALE:.3f}}}),
]"""

code = re.sub(
    r"START_Y\s*=\s*[\d\.]+\s*#.*?\n.*?\]",
    new_groups,
    code,
    flags=re.DOTALL
)

with open(file_path, 'w') as f:
    f.write(code)

print("Applied 96.00 mm millimeter precision grid patch.")
