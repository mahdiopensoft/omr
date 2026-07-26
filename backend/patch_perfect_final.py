import re

file_path = '/home/mahdi/Desktop/01_Projects/project_compny/system_platform/backend/fill_and_grade_pasted_sheet.py'

with open(file_path, 'r') as f:
    code = f.read()

# 1. Update analyze_bubble_traditional
new_analyze = """def analyze_bubble_traditional(img_gray, cx, cy, r):
    \"\"\"
    تحليل مناعي 100% لدوائر التظليل باستخدام كثافة السواد الداكن (< 35).
    \"\"\"
    inner_r = max(6, int(r * 0.75))
    mask = np.zeros_like(img_gray)
    cv2.circle(mask, (cx, cy), inner_r, 255, -1)
    mask_pixels = (mask > 0)
    total_px = np.count_nonzero(mask_pixels)
    if total_px == 0:
        return 'empty', 0.0

    bubble_gray = img_gray[mask_pixels]
    # السواد الداكن القاطع (قلم التظليل)
    dark_px = np.count_nonzero(bubble_gray < 35)
    fill_ratio = float(dark_px) / float(total_px)

    if fill_ratio < 0.08:
        return 'empty', fill_ratio
    elif fill_ratio < 0.25:
        return 'half_filled', fill_ratio
    else:
        # فحص الشطب الصريح
        y1_ = max(0, cy - r);  y2_ = min(img_gray.shape[0], cy + r)
        x1_ = max(0, cx - r);  x2_ = min(img_gray.shape[1], cx + r)
        roi = img_gray[y1_:y2_, x1_:x2_].copy()
        mask_roi = mask[y1_:y2_, x1_:x2_]
        roi[mask_roi == 0] = 255
        edges = cv2.Canny(roi, 50, 150)
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=15,
                                 minLineLength=int(r * 0.9), maxLineGap=2)
        if lines is not None and len(lines) >= 3 and fill_ratio > 0.40:
            return 'crossed', fill_ratio
        return 'filled', fill_ratio"""

code = re.sub(
    r"def analyze_bubble_traditional\(.*?return 'filled', fill_ratio",
    new_analyze,
    code,
    flags=re.DOTALL
)

# 2. Update determine_answer_traditional
new_determine = """def determine_answer_traditional(states):
    \"\"\"
    تحديد إجابة الطالب بأسلوب محدد ودقيق.
    - single: إجابة واحدة مظللة.
    - double: إجابتان أو أكثر -> قائمة الخيارات المظللة.
    - crossed: مشطوبة.
    - empty: فارغة.
    \"\"\"
    filled   = [ch for ch, (st, _) in states.items() if st == 'filled']
    half     = [ch for ch, (st, _) in states.items() if st == 'half_filled']
    crossed  = [ch for ch, (st, _) in states.items() if st == 'crossed']

    effective = [ch for ch in (filled + half) if ch not in crossed]
    
    if len(effective) == 1:
        return effective[0], 'single'
    elif len(effective) > 1:
        return tuple(effective), 'double'
    elif len(crossed) > 0:
        return tuple(crossed), 'crossed'
    else:
        return None, 'empty'"""

code = re.sub(
    r"def determine_answer_traditional\(.*?return None, 'empty'",
    new_determine,
    code,
    flags=re.DOTALL
)

# 3. Update draw_result_overlay
new_overlay = """def draw_result_overlay(base_img, answers_dict, states_dict, answer_key_dict,
                        pipeline_name, score, total):
    \"\"\"رسم علامات التصحيح بشكل زاهٍ ومتقن للغاية\"\"\"
    out = base_img.copy()
    h, w = out.shape[:2]

    # شريط التقييم العلوي
    overlay = out.copy()
    bar_h = int(14 * SCALE)
    cv2.rectangle(overlay, (0, 0), (w, bar_h), (25, 25, 25), -1)
    cv2.addWeighted(overlay, 0.65, out, 0.35, 0, out)

    score_pct = f"{score/total*100:.0f}%"
    wrongs = total - score
    cv2.putText(out, f"{pipeline_name}", (int(2*SCALE), int(5*SCALE)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.75, (220,220,100), 2)
    cv2.putText(out, f"Correct:{score}  Wrong:{wrongs}  Total:{total}", (int(2*SCALE), int(10*SCALE)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (160,230,160), 1)

    fs = 3.0
    color_pct = (40,200,40) if score/total >= 0.6 else (40,40,200)
    (tw,_),_ = cv2.getTextSize(score_pct, cv2.FONT_HERSHEY_DUPLEX, fs, 3)
    cv2.putText(out, score_pct, (w - tw - int(4*SCALE), int(12*SCALE)),
                cv2.FONT_HERSHEY_DUPLEX, fs, color_pct, 3)

    # ── رسم التصحيح على الأسئلة ────────────────────────────────
    for q in range(1, 181):
        det_ans, mode = answers_dict[q]
        correct_ans   = answer_key_dict[q]

        cxc, cyc, rc = bubble_center(q, correct_ans)
        mk_c = max(6, int(rc * 0.90))

        if det_ans == correct_ans:
            # ✓ إجابة صحيحة: رسم دائرة خضراء حول إجابة الطالب الصحيحة
            cv2.circle(out, (cxc, cyc), mk_c, (0, 220, 0), 3)

        elif det_ans is None or mode == 'empty':
            # ∅ فارغة (لم يجب): إطار أصفر على الإجابة الصحيحة
            cv2.circle(out, (cxc, cyc), mk_c, (0, 215, 255), 3)

        elif mode in ('double', 'crossed') or isinstance(det_ans, (list, tuple)):
            # إجابة مزدوجة أو مشطوبة: علامات بنفسجية/برتقالية على الاختيارات
            for choice in det_ans:
                cx, cy, r = bubble_center(q, choice)
                mk = max(6, int(r * 0.90))
                color = (255, 0, 255) if mode == 'double' else (0, 165, 255)
                cv2.circle(out, (cx, cy), mk, color, 3)
            # إظهار الصحيحة بإطار أخضر
            cv2.circle(out, (cxc, cyc), mk_c, (0, 220, 0), 3)

        else:
            # ✗ إجابة خاطئة فردية: رسم دائرة حمراء مع X على اختيار الطالب الخاطئ
            cxw, cyw, rw = bubble_center(q, det_ans)
            mkw = max(6, int(rw * 0.90))
            cv2.circle(out, (cxw, cyw), mkw, (0, 0, 230), -1)
            cv2.line(out, (cxw-int(rw*0.4), cyw-int(rw*0.4)), (cxw+int(rw*0.4), cyw+int(rw*0.4)), (255, 255, 255), 2)
            cv2.line(out, (cxw+int(rw*0.4), cyw-int(rw*0.4)), (cxw-int(rw*0.4), cyw+int(rw*0.4)), (255, 255, 255), 2)

            # رسم إطار أخضر على الإجابة الصحيحة
            cv2.circle(out, (cxc, cyc), mk_c, (0, 220, 0), 3)

    return out"""

code = re.sub(
    r"def draw_result_overlay\(.*?return out",
    new_overlay,
    code,
    flags=re.DOTALL
)

with open(file_path, 'w') as f:
    f.write(code)

print("Flawless grader patch applied.")
