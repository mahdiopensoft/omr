import fill_and_grade_pasted_sheet as fgs

print("Breakdown of first 20 questions:")
print("Q_ID | Student Choice | Fill Type | Trad Detected | Mode | Correct Key | Status")
print("-" * 75)
for q in range(1, 21):
    student_c, fill_t = fgs.student_answers[q]
    trad_ans, mode = fgs.trad_answers[q]
    key = fgs.answer_key[q]
    status = "OK" if trad_ans == key else "WRONG"
    print(f"Q{q:<3} | {str(student_c):<14} | {fill_t:<11} | {str(trad_ans):<13} | {mode:<6} | {key:<11} | {status}")

