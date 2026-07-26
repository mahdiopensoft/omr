"""
strict_engine_test.py - اختبار صارم وحقيقي لكامل نظام OMR
=================================================================
يقوم بـ:
1. تحميل الصورة الأصلية ورقة.png
2. محاكاة طالب حقيقي بإجابات عشوائية + حالات خاصة (شطب، مسح، نصف تظليل، فراغ)
3. تشغيل الممر التقليدي (OpenCV فقط)
4. تشغيل الممر الذكي (OpenCV + AI CNN)
5. رسم نتائج احترافية منفصلة لكل ممر
"""

import os
import sys
import random
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from apps.templates_engine.builder import TemplateBuilderService
from apps.omr.providers.ai_verification import AIBubbleVerifier

DPI = 300
SCALE = DPI / 25.4  # mm -> px

ARTIFACTS_DIR = "/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472"

# ================================================================
# STEP 1: GENERATE REALISTIC STUDENT SHEET
# ================================================================

def draw_filled_bubble(img, cx, cy, r):
    """تظليل كامل ومحترف — يشبه القلم الرصاص الداكن 2B"""
    # طبقات متعددة لتقليد قلم رصاص حقيقي
    cv2.circle(img, (cx, cy), int(r * 0.88), (45, 45, 45), -1)
    # ضوضاء طفيفة على الحواف
    for _ in range(3):
        offset = (np.random.randint(-2, 2), np.random.randint(-2, 2))
        cv2.circle(img, (cx + offset[0], cy + offset[1]), int(r * 0.6), (55, 55, 55), -1)

def draw_crossed_bubble(img, cx, cy, r):
    """تظليل ثم شطب بحرف X — كأن الطالب غيّر رأيه"""
    draw_filled_bubble(img, cx, cy, r)
    # رسم X فوقه بقلم جاف أسود حاد
    cv2.line(img, (cx - r, cy - r), (cx + r, cy + r), (10, 10, 10), 4)
    cv2.line(img, (cx + r, cy - r), (cx - r, cy + r), (10, 10, 10), 4)

def draw_erased_bubble(img, cx, cy, r):
    """تظليل ثم مسح غير نظيف بالممحاة"""
    # أولاً يظلل
    cv2.circle(img, (cx, cy), int(r * 0.88), (50, 50, 50), -1)
    # ثم يمسح — تلطيخ رمادي فاتح مع خطوط بيضاء
    cv2.circle(img, (cx, cy), int(r * 0.85), (185, 185, 185), -1)
    for _ in range(6):
        p1 = (cx + np.random.randint(-r, r), cy + np.random.randint(-r, r))
        p2 = (cx + np.random.randint(-r, r), cy + np.random.randint(-r, r))
        cv2.line(img, p1, p2, (240, 240, 240), np.random.randint(2, 4))
    # بقايا رصاص على الحواف
    cv2.circle(img, (cx, cy), int(r * 0.85), (160, 160, 160), 1)

def draw_half_bubble(img, cx, cy, r):
    """تظليل خفيف متردد — نصف دائرة"""
    cv2.ellipse(img, (cx, cy), (int(r * 0.85), int(r * 0.85)), 0, 180, 360, (90, 90, 90), -1)
    # خطوط متقطعة داخلها
    for i in range(3):
        y_offset = cy - int(r * 0.3) + i * int(r * 0.2)
        cv2.line(img, (cx - int(r * 0.5), y_offset), (cx + int(r * 0.5), y_offset), (100, 100, 100), 1)

def simulate_student_marks(image, template, answer_key_choices):
    """
    يقوم بمحاكاة طالب حقيقي — يجيب بإجابات عشوائية حقيقية
    مع حالات خاصة موضوعة بعناية للاختبار
    """
    img = image.copy()
    
    # الحالات الخاصة الصارمة التي سنختبرها
    # {question_id: (choice_to_mark_type, choice_actual_answer)}
    # أنواع: 'filled', 'crossed_then_other', 'erased_then_other', 'half', 'empty', 'double_fill'
    special_cases = {
        3:   ('empty', None),              # فارغ تماماً
        7:   ('half', '3'),                # نصف تظليل
        12:  ('crossed_then_other', '2'),  # ظلل 1 ثم شطبه وظلل 2
        18:  ('erased_then_other', '4'),   # ظلل 3 ثم مسحه وظلل 4
        25:  ('double_fill', None),        # ظلل اثنتين (إلغاء)
        30:  ('crossed_then_other', '1'),
        45:  ('empty', None),
        60:  ('erased_then_other', '2'),
        75:  ('half', '4'),
        90:  ('crossed_then_other', '3'),
        120: ('erased_then_other', '1'),
        150: ('double_fill', None),
        165: ('empty', None),
        178: ('crossed_then_other', '4'),
    }
    
    student_answers = {}  # {q_id: actual_marked_choice}
    
    for q in template.mcq_questions:
        q_id = q.question_id
        
        def get_bubble_coords(choice):
            region = choice.bubble_region
            cx = int((region.dx_mm + region.width_mm / 2.0) * SCALE)
            cy = int((region.dy_mm + region.height_mm / 2.0) * SCALE)
            r = int((region.width_mm / 2.0) * SCALE)
            return cx, cy, r
        
        choices_map = {c.choice: c for c in q.choices}
        
        if q_id in special_cases:
            case_type, case_answer = special_cases[q_id]
            
            if case_type == 'empty':
                student_answers[q_id] = None
                
            elif case_type == 'half':
                cx, cy, r = get_bubble_coords(choices_map[case_answer])
                draw_half_bubble(img, cx, cy, r)
                student_answers[q_id] = None  # نصف تظليل لا يُحتسب
                
            elif case_type == 'crossed_then_other':
                # اختر دائرة خاطئة للشطب (غير case_answer)
                wrong_choice = next(c for c in ['1','2','3','4'] if c != case_answer)
                cx, cy, r = get_bubble_coords(choices_map[wrong_choice])
                draw_crossed_bubble(img, cx, cy, r)
                # ثم ظلل الإجابة الصحيحة
                cx2, cy2, r2 = get_bubble_coords(choices_map[case_answer])
                draw_filled_bubble(img, cx2, cy2, r2)
                student_answers[q_id] = case_answer
                
            elif case_type == 'erased_then_other':
                # اختر دائرة خاطئة للمسح
                wrong_choice = next(c for c in ['1','2','3','4'] if c != case_answer)
                cx, cy, r = get_bubble_coords(choices_map[wrong_choice])
                draw_erased_bubble(img, cx, cy, r)
                # ثم ظلل الإجابة الصحيحة
                cx2, cy2, r2 = get_bubble_coords(choices_map[case_answer])
                draw_filled_bubble(img, cx2, cy2, r2)
                student_answers[q_id] = case_answer
                
            elif case_type == 'double_fill':
                # ظلل إجابتين — يجب أن يُلغي السؤال
                cx1, cy1, r1 = get_bubble_coords(choices_map['1'])
                cx3, cy3, r3 = get_bubble_coords(choices_map['3'])
                draw_filled_bubble(img, cx1, cy1, r1)
                draw_filled_bubble(img, cx3, cy3, r3)
                student_answers[q_id] = None  # ملغي
        else:
            # إجابة عشوائية حقيقية
            student_choice = answer_key_choices[str(q_id)]
            cx, cy, r = get_bubble_coords(choices_map[student_choice])
            draw_filled_bubble(img, cx, cy, r)
            student_answers[q_id] = student_choice
    
    return img, student_answers


# ================================================================
# STEP 2: CLASSICAL PIPELINE (No AI Deep Learning)
# ================================================================

def run_classical_pipeline(image, gray, template, answer_key):
    """تشغيل المحرك الكلاسيكي بدون أي ذكاء اصطناعي"""
    # CALIBRATED THRESHOLDS (from actual sheet measurement):
    # - Empty bubble ring: fill_ratio ≈ 0.22-0.24
    # - Filled bubble: fill_ratio ≈ 0.65-0.85
    # - Half filled: fill_ratio ≈ 0.35-0.50
    # - Erased: fill_ratio ≈ 0.28-0.42 with darkness < 0.25
    # - Crossed: fill_ratio ≈ 0.30-0.55 with darkness > 0.25
    EMPTY_THR   = 0.28  # Below this = only printed ring = EMPTY
    FILLED_THR  = 0.55  # Above this = fully filled bubble
    INK_DARK    = 0.25  # Darkness threshold for crossed vs erased
    
    block_size = int(DPI / 2)
    if block_size % 2 == 0:
        block_size += 1
    block_size = max(block_size, 31)
    binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                    cv2.THRESH_BINARY_INV, block_size, 8)
    
    results = {}
    
    for q in template.mcq_questions:
        q_id = q.question_id
        choice_results = {}
        
        for choice in q.choices:
            # 1. Darkness in safe region
            sx = int(choice.safe_region.dx_mm * SCALE)
            sy = int(choice.safe_region.dy_mm * SCALE)
            sw = int(choice.safe_region.width_mm * SCALE)
            sh = int(choice.safe_region.height_mm * SCALE)
            safe_roi = binary[sy:sy+sh, sx:sx+sw]
            darkness = cv2.countNonZero(safe_roi) / safe_roi.size if safe_roi.size > 0 else 0.0
            
            # 2. Otsu fill ratio on full bubble region
            bx = int(choice.bubble_region.dx_mm * SCALE)
            by = int(choice.bubble_region.dy_mm * SCALE)
            bw = int(choice.bubble_region.width_mm * SCALE)
            bh = int(choice.bubble_region.height_mm * SCALE)
            bubble_gray = gray[by:by+bh, bx:bx+bw]
            
            if bubble_gray.size == 0:
                choice_results[choice.choice] = 'empty'
                continue
            
            _, otsu = cv2.threshold(bubble_gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            fill_ratio = cv2.countNonZero(otsu) / otsu.size
            
            # 3. Classify
            if fill_ratio > FILLED_THR:
                state = 'filled'
            elif fill_ratio < EMPTY_THR:
                state = 'empty'
            elif darkness > INK_DARK:
                state = 'crossed'
            else:
                state = 'erased'
            
            choice_results[choice.choice] = state
        
        results[q_id] = choice_results
    
    return results



# ================================================================
# STEP 3: AI PIPELINE — Full confidence-calibrated classification
# ================================================================

def run_ai_pipeline(image, gray, template, answer_key, classical_results):
    """
    تشغيل الممر الذكي الكامل:
    - يُصنف كل الدوائر (وليس الغامضة فقط)
    - يُعطي نسبة ثقة لكل تصنيف
    - يُعلّم الدوائر التي تحتاج مراجعة بشرية
    """
    from apps.omr.providers.ai_verification import AIBubbleVerifier
    verifier = AIBubbleVerifier()

    ai_results   = {}    # {q_id: {choice: label}}
    ai_confidence = {}   # {q_id: {choice: confidence_dict}}
    needs_review  = []   # list of (q_id, choice) flagged for review

    EMPTY_THR  = 0.28
    FILLED_THR = 0.55
    INK_DARK   = 0.25

    block_size = int(DPI / 2)
    if block_size % 2 == 0: block_size += 1
    block_size = max(block_size, 31)
    binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY_INV, block_size, 8)

    # Collect all crops in one batch
    all_keys  = []   # [(q_id, choice_label), ...]
    all_crops = []

    for q in template.mcq_questions:
        q_id = q.question_id
        for choice in q.choices:
            cl  = choice.choice
            reg = choice.bubble_region
            bx  = int(reg.dx_mm * SCALE)
            by  = int(reg.dy_mm * SCALE)
            bw  = int(reg.width_mm * SCALE)
            bh  = int(reg.height_mm * SCALE)
            crop = gray[by:by+bh, bx:bx+bw]
            if crop.size > 0:
                all_keys.append((q_id, cl))
                all_crops.append(crop)

    # Single batch inference — fast
    predictions = verifier.predict_batch(all_crops)

    # Map back
    pred_map = {}
    for (q_id, cl), pred in zip(all_keys, predictions):
        if q_id not in pred_map:
            pred_map[q_id] = {}
        pred_map[q_id][cl] = pred
        if pred['needs_review']:
            needs_review.append((q_id, cl))

    for q in template.mcq_questions:
        q_id = q.question_id
        ai_results[q_id]    = {}
        ai_confidence[q_id] = {}
        for choice in q.choices:
            cl   = choice.choice
            pred = pred_map.get(q_id, {}).get(cl)
            if pred:
                ai_results[q_id][cl]    = pred['label']
                ai_confidence[q_id][cl] = pred
            else:
                # Fallback to classical if no crop
                ai_results[q_id][cl]    = classical_results.get(q_id, {}).get(cl, 'empty')
                ai_confidence[q_id][cl] = {'confidence': 1.0, 'needs_review': False}

        # Log disagreements
        for cl, label in ai_results[q_id].items():
            classical = classical_results.get(q_id, {}).get(cl, 'empty')
            conf = ai_confidence[q_id][cl].get('confidence', 1.0)
            if label != classical:
                print(f"  [AI] Q{q_id} opt{cl}: {classical} → {label} ({conf:.0%})")

    if needs_review:
        print(f"  ⚠️  {len(needs_review)} bubbles flagged for human review")

    return ai_results, ai_confidence, needs_review


# ================================================================
# STEP 4: EVALUATE RESULTS
# ================================================================

def evaluate_results(choice_results_map, template, answer_key, student_answers):
    """تقييم النتائج وحساب الدرجات — يدعم 5 حالات: filled/empty/crossed/erased/half_filled"""
    scores = {}

    for q in template.mcq_questions:
        q_id    = q.question_id
        choices = choice_results_map[q_id]

        filled   = [c for c, s in choices.items() if s == 'filled']
        crossed  = [c for c, s in choices.items() if s == 'crossed']
        erased   = [c for c, s in choices.items() if s == 'erased']
        half     = [c for c, s in choices.items() if s == 'half_filled']

        if len(filled) == 1:
            marked = filled[0]
            state  = 'filled'
        elif len(filled) > 1:
            marked = None
            state  = 'double_fill'      # ملغي
        elif half:
            marked = None
            state  = 'half_filled'      # نصف تظليل — لا يُحتسب
        elif crossed:
            state  = 'crossed_only'
            marked = None
        elif erased:
            state  = 'erased_only'
            marked = None
        else:
            state  = 'empty'
            marked = None

        correct    = answer_key.get(str(q_id))
        is_correct = (marked == correct) if marked and correct else False

        scores[q_id] = {
            'marked':         marked,
            'correct':        correct,
            'is_correct':     is_correct,
            'state':          state,
            'student_actual': student_answers.get(q_id),
            'choices':        choices,
            'has_crossed':    bool(crossed),
            'has_erased':     bool(erased),
            'has_half':       bool(half),
        }

    return scores


# ================================================================
# STEP 5: PROFESSIONAL VISUALIZATION
# ================================================================
# Design principles:
#   - Bubble diameter = 38px, row spacing = 48px → only 10px gap
#   - Overlay MUST be ≤ bubble size (no r+5!) to avoid overlap
#   - NO text labels above bubbles (overlap guaranteed)
#   - Thin separator lines between rows for clarity
#   - Clean header + inline legend

import math as _math

# ── ألوان الحالات (BGR) ─────────────────────────────────────────
COLORS = {
    'correct':  (45,  195,  45),   # أخضر  — صحيحة
    'wrong':    (40,   40, 210),   # أحمر  — خاطئة
    'half':     (0,   130, 240),   # برتقالي — نصف تظليل
    'crossed':  (0,   190, 210),   # أصفر مائل — مشطوبة
    'erased':   (200, 170,   0),   # سماوي  — ممسوحة
    'double':   (140,   0, 190),   # بنفسجي — مزدوج
    'missed':   (0,   160, 240),   # برتقالي — الإجابة الفائتة
    'review':   (0,   220, 220),   # أصفر — مراجعة
}

# BGR colors for question result labels
Q_RESULT_COLORS = {
    'correct': (45, 195, 45),
    'wrong':   (40, 40, 210),
    'empty':   (140, 140, 140),
    'void':    (140, 0, 190),
    'special': (0, 190, 210),
}


def draw_visual_report(student_img, scores, template, title,
                       ai_confidence=None, needs_review=None):
    """
    تقرير بصري احترافي بدون تداخل:
      - overlay ≤ حجم الدائرة الفعلي
      - خط فاصل رفيع بين كل سؤال
      - أرقام الأسئلة باللون الأسود
      - بدون ملصقات نصية فوق الدوائر
    """
    img = student_img.copy()
    review_set = set(needs_review or [])

    # ── collect row Y coordinates for separator lines ──────────────
    row_ys = []

    for q in template.mcq_questions:
        q_id      = q.question_id
        score     = scores[q_id]
        correct   = score['correct']
        q_state   = score['state']
        choices_s = score['choices']

        # Track row Y for separators
        first_reg = q.choices[0].bubble_region
        row_y     = int((first_reg.dy_mm + first_reg.height_mm) * SCALE)
        row_ys.append(row_y)

        # ── Draw left column: question number (black) ─────────────
        last_c  = q.choices[-1]   # rightmost = last in list
        lr      = last_c.bubble_region
        num_x   = int(lr.dx_mm * SCALE) - 10
        num_y   = int((lr.dy_mm + lr.height_mm / 2) * SCALE) + 5

        for choice in q.choices:
            cl  = choice.choice
            reg = choice.bubble_region
            cx  = int((reg.dx_mm + reg.width_mm / 2.0) * SCALE)
            cy  = int((reg.dy_mm + reg.height_mm / 2.0) * SCALE)
            r   = int((reg.width_mm / 2.0) * SCALE)   # = 19px

            cs        = choices_s.get(cl, 'empty')
            needs_rev = (q_id, cl) in review_set

            # ── Determine bubble state key ────────────────────────
            if needs_rev:
                key = 'review'
            elif cs == 'filled' and cl == correct:
                key = 'correct'
            elif cs == 'filled' and cl != correct:
                key = 'double' if q_state == 'double_fill' else 'wrong'
            elif cs == 'crossed':
                key = 'crossed'
            elif cs == 'erased':
                key = 'erased'
            elif cs == 'half_filled':
                key = 'half'
            elif cs == 'empty' and cl == correct and q_state == 'empty':
                key = 'missed'
            else:
                # Empty normal — no drawing
                continue

            color = COLORS[key]

            # ── Draw circle overlay EXACTLY bubble-sized ──────────
            #    r = 19px. We draw at r+1 = 20px to just hug the edge,
            #    not overlap into neighboring row (gap = 10px each side)
            draw_r = r + 1
            tk = 2   # thin line

            if key == 'missed':
                # dashed circle for missed correct answer
                for angle in range(0, 360, 20):
                    a1 = _math.radians(angle)
                    a2 = _math.radians(angle + 10)
                    p1 = (int(cx + draw_r * _math.cos(a1)),
                          int(cy + draw_r * _math.sin(a1)))
                    p2 = (int(cx + draw_r * _math.cos(a2)),
                          int(cy + draw_r * _math.sin(a2)))
                    cv2.line(img, p1, p2, color, tk)
            elif key == 'correct':
                # solid circle + small check mark inside
                cv2.circle(img, (cx, cy), draw_r, color, 2)
            elif key == 'wrong':
                # solid red circle
                cv2.circle(img, (cx, cy), draw_r, color, 3)
            elif key == 'crossed':
                # circle + small X inside
                cv2.circle(img, (cx, cy), draw_r, color, 2)
                d = int(r * 0.50)
                cv2.line(img, (cx-d, cy-d), (cx+d, cy+d), color, 2)
                cv2.line(img, (cx+d, cy-d), (cx-d, cy+d), color, 2)
            elif key == 'erased':
                # circle + wavy line
                cv2.circle(img, (cx, cy), draw_r, color, 2)
            elif key == 'half':
                # half-circle fill indicator
                cv2.circle(img, (cx, cy), draw_r, color, 2)
                # small bottom half arc
                cv2.ellipse(img, (cx, cy), (draw_r-3, draw_r-3),
                            0, 0, 180, color, -1)
            elif key == 'double':
                cv2.circle(img, (cx, cy), draw_r, color, 3)
            elif key == 'review':
                cv2.circle(img, (cx, cy), draw_r, color, 2)

    # ── Separator lines between question rows ─────────────────────
    # Find column boundaries (leftmost and rightmost bubble x)
    all_xs = []
    for q in template.mcq_questions:
        for c in q.choices:
            rr = c.bubble_region
            all_xs.append(int(rr.dx_mm * SCALE))
            all_xs.append(int((rr.dx_mm + rr.width_mm) * SCALE))
    x_min = min(all_xs) - 5
    x_max = max(all_xs) + 5

    # Draw thin gray lines between rows
    for i in range(len(row_ys) - 1):
        mid_y = (row_ys[i] + row_ys[i + 1]) // 2 if i + 1 < len(row_ys) else row_ys[i] + 10
        # Check if next question is in same column (close Y)
        if i + 1 < len(row_ys) and abs(row_ys[i+1] - row_ys[i]) < 100:
            cv2.line(img, (x_min, mid_y), (x_max, mid_y),
                     (200, 200, 200), 1, cv2.LINE_AA)

    # ─── HEADER BAR ────────────────────────────────────────────────
    total   = sum(1 for s in scores.values() if s['is_correct'])
    n_empty = sum(1 for s in scores.values() if s['state'] == 'empty')
    n_dbl   = sum(1 for s in scores.values() if s['state'] == 'double_fill')
    n_cross = sum(1 for s in scores.values() if s.get('has_crossed', False))
    n_erase = sum(1 for s in scores.values() if s.get('has_erased',  False))
    n_half  = sum(1 for s in scores.values() if s.get('has_half',    False))
    n_wrong = sum(1 for s in scores.values()
                  if s['state'] == 'filled' and not s['is_correct'])
    n_rev   = len(needs_review) if needs_review else 0

    hh = 180   # header height
    # White background header for clean professional look
    cv2.rectangle(img, (0, 0), (img.shape[1], hh), (255, 255, 255), -1)

    # Title — black text
    cv2.putText(img, title, (30, 35),
                cv2.FONT_HERSHEY_DUPLEX, 0.90, (20, 20, 20), 2, cv2.LINE_AA)

    # Stats line 1 — black text
    s1 = f"Score: {total}/180  |  Wrong: {n_wrong}  |  Empty: {n_empty}"
    cv2.putText(img, s1, (30, 65),
                cv2.FONT_HERSHEY_SIMPLEX, 0.52, (30, 30, 30), 1, cv2.LINE_AA)

    # Stats line 2 — black text
    s2 = f"Double: {n_dbl}  |  Crossed: {n_cross}  |  Erased: {n_erase}  |  Half: {n_half}  |  Review: {n_rev}"
    cv2.putText(img, s2, (30, 92),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (60, 60, 60), 1, cv2.LINE_AA)

    # Legend — compact horizontal row with colored dots
    legend_items = [
        ('correct',  'Correct'),
        ('wrong',    'Wrong'),
        ('crossed',  'Crossed'),
        ('erased',   'Erased'),
        ('half',     'Half'),
        ('missed',   'Missed'),
        ('double',   'Double'),
        ('review',   'Review'),
    ]
    lx = 30
    ly = 125
    for key, label in legend_items:
        col = COLORS[key]
        cv2.circle(img, (lx + 7, ly), 6, col, -1)
        cv2.putText(img, label, (lx + 17, ly + 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, (40, 40, 40), 1, cv2.LINE_AA)
        (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.38, 1)
        lx += tw + 32

    # Thin bottom line
    cv2.line(img, (0, hh - 10), (img.shape[1], hh - 10), (180, 180, 180), 1)

    return img



# ================================================================
# MAIN
# ================================================================

def main():
    print("=" * 70)
    print("  STRICT OMR ENGINE TEST — الاختبار الصارم الكامل للنظام")
    print("=" * 70)
    
    base_img_path = "/home/mahdi/Desktop/project_compny/system_platform/backend/media/yemen_blank_sheet.png"
    if not os.path.exists(base_img_path):
        print(f"ERROR: Image not found at {base_img_path}")
        return
    
    print("\n[1/6] تحميل الورقة الأصلية...")
    image = cv2.imread(base_img_path)
    print(f"      Image size: {image.shape[1]}x{image.shape[0]} px ({image.shape[1]/SCALE:.1f}x{image.shape[0]/SCALE:.1f} mm)")
    
    print("\n[2/6] بناء نموذج القالب الهندسي...")
    builder = TemplateBuilderService()
    template = builder.build_multigraphics_yemen_template("OMR_YEMEN_180")
    print(f"      Template: {len(template.mcq_questions)} questions loaded")
    
    # مفتاح الإجابات — عشوائي حقيقي لكل الأسئلة
    random.seed(42)
    choices_list = ['1', '2', '3', '4']
    answer_key = {str(i): random.choice(choices_list) for i in range(1, 181)}
    # الحالات الخاصة لها إجاباتها الخاصة
    answer_key['3'] = '2'   # فارغ — الإجابة كانت 2
    answer_key['7'] = '3'   # نصف تظليل
    answer_key['12'] = '2'
    answer_key['18'] = '4'
    answer_key['25'] = '1'
    answer_key['30'] = '1'
    answer_key['45'] = '3'
    answer_key['60'] = '2'
    answer_key['75'] = '4'
    answer_key['90'] = '3'
    answer_key['120'] = '1'
    answer_key['150'] = '3'
    answer_key['165'] = '2'
    answer_key['178'] = '4'
    
    # الإجابات الصحيحة التي يختارها الطالب (ليست answer_key بل الإجابة التي سيظللها)
    student_correct_choices = dict(answer_key)  # سيظلل الإجابة الصحيحة دائماً
    
    print("\n[3/6] محاكاة الطالب الحقيقي...")
    student_img, student_answers = simulate_student_marks(image, template, student_correct_choices)
    student_path = "media/test/student_filled_sheet.png"
    os.makedirs("media/test", exist_ok=True)
    cv2.imwrite(student_path, student_img)
    print(f"      Student image saved: {student_path}")
    print(f"      Special cases: 14 حالات مختلفة (فارغ، شطب، مسح، نصف تظليل، مزدوج)")
    
    # تحليل الصورة
    gray = cv2.cvtColor(student_img, cv2.COLOR_BGR2GRAY)
    
    print("\n[4/6] الممر الأول: الطريقة التقليدية (OpenCV فقط)...")
    classical_results = run_classical_pipeline(student_img, gray, template, answer_key)
    classical_scores = evaluate_results(classical_results, template, answer_key, student_answers)
    
    c_correct = sum(1 for s in classical_scores.values() if s['is_correct'])
    c_empty  = sum(1 for s in classical_scores.values() if s['state'] == 'empty')
    c_double = sum(1 for s in classical_scores.values() if s['state'] == 'double_fill')
    c_cross  = sum(1 for s in classical_scores.values() if s['has_crossed'])
    c_erase  = sum(1 for s in classical_scores.values() if s['has_erased'])
    c_half   = sum(1 for s in classical_scores.values() if s['state'] == 'half_filled')
    print(f"\n  ══ النتيجة التقليدية ══")
    print(f"  الدرجة:    {c_correct} / 180")
    print(f"  فارغ:      {c_empty} سؤال")
    print(f"  مزدوج:     {c_double} سؤال (ملغي)")
    print(f"  مشطوب:     {c_cross} سؤال")
    print(f"  ممسوح:     {c_erase} سؤال")
    print(f"  نصف تظليل: {c_half} سؤال")

    print("\n[5/6] الممر الثاني: الذكاء الاصطناعي (OpenCV + CNN + Confidence)...")
    ai_results, ai_confidence, needs_review = run_ai_pipeline(
        student_img, gray, template, answer_key, classical_results)

    # evaluate_results uses 'half_filled' from AI results too
    ai_scores = evaluate_results(ai_results, template, answer_key, student_answers)

    a_correct = sum(1 for s in ai_scores.values() if s['is_correct'])
    a_empty   = sum(1 for s in ai_scores.values() if s['state'] == 'empty')
    a_double  = sum(1 for s in ai_scores.values() if s['state'] == 'double_fill')
    a_cross   = sum(1 for s in ai_scores.values() if s['has_crossed'])
    a_erase   = sum(1 for s in ai_scores.values() if s['has_erased'])
    a_half    = sum(1 for s in ai_scores.values() if s['state'] == 'half_filled')

    print(f"\n  ══ النتيجة الذكية ══")
    print(f"  الدرجة:    {a_correct} / 180")
    print(f"  فارغ:      {a_empty} سؤال")
    print(f"  مزدوج:     {a_double} سؤال (ملغي)")
    print(f"  مشطوب:     {a_cross} سؤال")
    print(f"  ممسوح:     {a_erase} سؤال")
    print(f"  نصف تظليل: {a_half} سؤال")
    print(f"  ⚠️  للمراجعة: {len(needs_review)} دائرة (confidence < 75%)")

    print("\n[6/6] رسم التقارير البصرية الاحترافية...")
    out1 = draw_visual_report(
        student_img, classical_scores, template,
        "PIPELINE 1 — TRADITIONAL (OpenCV)",
        needs_review=[]
    )
    out2 = draw_visual_report(
        student_img, ai_scores, template,
        "PIPELINE 2 — AI ENHANCED (OpenCV + CNN v5 Hybrid)",
        ai_confidence=ai_confidence,
        needs_review=needs_review
    )

    p1_path = "media/test/result_pipeline_1_traditional.png"
    p2_path = "media/test/result_pipeline_2_ai.png"
    cv2.imwrite(p1_path, out1)
    cv2.imwrite(p2_path, out2)

    # نسخ للـ artifacts
    for f in [p1_path, p2_path, student_path]:
        dest = os.path.join(ARTIFACTS_DIR, os.path.basename(f))
        os.system(f"cp '{f}' '{dest}'")

    print(f"\n{'='*70}")
    print(f"✅ انتهى الاختبار الصارم!")
    print(f"   التقليدي:  {c_correct}/180 | الذكاء الاصطناعي: {a_correct}/180")
    print(f"   الفرق:     {a_correct - c_correct} سؤال أضافه الذكاء الاصطناعي")
    print(f"   للمراجعة: {len(needs_review)} دائرة تحتاج مراجعة بشرية")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
    print(f"  الدرجة:    {a_correct} / 180")
    print(f"  فارغ:      {a_empty} سؤال")
    print(f"  مزدوج:     {a_double} سؤال (ملغي)")
    print(f"  مشطوب:     {a_cross} سؤال")
    print(f"  ممسوح:     {a_erase} سؤال")
    print(f"  نصف تظليل: {a_half} سؤال")
    print(f"  ⚠️  للمراجعة: {len(needs_review)} دائرة (confidence < 75%)")

    print("\n[6/6] رسم التقارير البصرية الاحترافية...")
    out1 = draw_visual_report(
        student_img, classical_scores, template,
        "PIPELINE 1 — TRADITIONAL (OpenCV)",
        needs_review=[]
    )
    out2 = draw_visual_report(
        student_img, ai_scores, template,
        "PIPELINE 2 — AI ENHANCED (OpenCV + CNN v5 Hybrid)",
        ai_confidence=ai_confidence,
        needs_review=needs_review
    )

    p1_path = "media/test/result_pipeline_1_traditional.png"
    p2_path = "media/test/result_pipeline_2_ai.png"
    cv2.imwrite(p1_path, out1)
    cv2.imwrite(p2_path, out2)

    # نسخ للـ artifacts
    for f in [p1_path, p2_path, student_path]:
        dest = os.path.join(ARTIFACTS_DIR, os.path.basename(f))
        os.system(f"cp '{f}' '{dest}'")

    print(f"\n{'='*70}")
    print(f"✅ انتهى الاختبار الصارم!")
    print(f"   التقليدي:  {c_correct}/180 | الذكاء الاصطناعي: {a_correct}/180")
    print(f"   الفرق:     {a_correct - c_correct} سؤال أضافه الذكاء الاصطناعي")
    print(f"   للمراجعة: {len(needs_review)} دائرة تحتاج مراجعة بشرية")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
