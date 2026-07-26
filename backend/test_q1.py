import cv2
import random

# Load the file
with open('fill_and_grade_pasted_sheet.py', 'r') as f:
    code = f.read()

# Execute it up to the evaluation part to see what happens
exec(code)

print("Q1 Student Answer:", student_answers[1])
print("Q1 Answer Key:", answer_key[1])
print("Q1 Detected Trad:", trad_answers[1])
print("Q1 States Trad:", states_for_draw_trad[1])

