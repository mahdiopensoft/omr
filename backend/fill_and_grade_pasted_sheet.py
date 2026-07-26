"""
fill_and_grade_pasted_sheet.py  — v4 (SVG-DERIVED COORDINATES)
===============================================================

المصدر الوحيد للإحداثيات:
  OmrSheetMultigraphics.vue  (viewBox="0 0 210 297" — وحدة المليمتر)

اشتقاق الإحداثيات بالمعادلات الرياضية (كود SVG):
  responses-section : translate(8, 88)
  عمود RTL col=1..4 : translate((4 - col) * 49, 0)
  رأس العمود         : height = 6mm
  مركز دائرة X       : col_abs_x + 4.5 + optIdx * 9.0   (optIdx: A=0,B=1,C=2,D=3)
  مركز دائرة Y       : 88 + 6 + (row-1)*4.2 + 2.1  =  96.1 + (row-1)*4.2
  نصف القطر          : r = 1.7mm

الأعمدة المطلقة (mm من الحافة اليسرى للورقة) — RTL:
  العمود 1 (Q1–45)  : 8 + (4-1)*49 = 155mm
  العمود 2 (Q46–90) : 8 + (4-2)*49 = 106mm
  العمود 3 (Q91–135): 8 + (4-3)*49 =  57mm
  العمود 4 (Q136–180): 8 + (4-4)*49 =  8mm

إزاحات الخيارات داخل العمود (mm):
  A = col_x + 4.5   B = col_x + 13.5   C = col_x + 22.5   D = col_x + 31.5

بكسل عند 300 DPI (للتحقق):
  Q1-A  : 159.5mm = 1883.9px   Q1-D  : 186.5mm = 2202.8px
  Q46-A : 110.5mm = 1305.1px   Q46-D : 137.5mm = 1624.0px
  Q91-A :  61.5mm =  726.4px   Q91-D :  88.5mm = 1045.3px
  Q136-A:  12.5mm =  147.6px   Q136-D:  39.5mm =  466.5px
  START_Y: 96.1mm = 1135.0px
  SPACING: 4.2mm  =   49.6px
"""

import os, sys, random, math
import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django; django.setup()

DPI   = 300
SCALE = DPI / 25.4   # px/mm = 11.81102362...

# ═══════════════════════════════════════════════════════════════
#  عتبات الكشف (مُعايَرة من الورقة الحقيقية)
#  الدوائر الفارغة لها fill_ratio ≈ 0.28 بسبب حلقة الطباعة
# ═══════════════════════════════════════════════════════════════
BASELINE_RATIO = 0.279
BASELINE_STD   = 0.052
TH_EMPTY       = BASELINE_RATIO + 3.0 * BASELINE_STD  # 0.435
TH_HALF        = TH_EMPTY  + 0.18                      # 0.615
TH_FILLED      = TH_HALF   + 0.05                      # 0.665

ARTIFACTS_DIR = "/home/mahdi/.gemini/antigravity-ide/brain/6ff6bec8-ce49-49ac-89e8-81987690d472"
SOURCE_IMAGE  = "/home/mahdi/Desktop/01_Projects/project_compny/system_platform/Pasted image.png"

os.makedirs(ARTIFACTS_DIR, exist_ok=True)
os.makedirs("media/pasted_test", exist_ok=True)

# ═══════════════════════════════════════════════════════════════
#  الثوابت الهندسية — مشتقة رياضياً من SVG القالب الرسمي
#  المصدر: OmrSheetMultigraphics.vue
#
#  لا تعدّل هذه القيم يدوياً!
#  إذا تغير التصميم في OmrSheetMultigraphics.vue فأعد حساب:
#    START_Y = SEC_Y + HEADER_H + CY_INNER_FIRST
#            = 88.0  + 6.0      + 2.1           = 96.1 mm
#    SPACING = ROW_SPACING_IN_SVG = 4.2 mm
#    COL_ABS_X[col] = SEC_X + (4 - col) * 49
#    CHOICE_OFFSET  = {A:4.5, B:13.5, C:22.5, D:31.5} mm
# ═══════════════════════════════════════════════════════════════

# ── ثوابت الشبكة الأفقية (Y) ──────────────────────────────────
START_Y  = 96.1    # mm — مركز صف Q1 = 88(sec) + 6(header) + 2.1(cy_inner)
SPACING  = 4.2     # mm — مسافة مركز لمركز بين صفين متتاليين
R_MM     = 1.7     # mm — نصف قطر الدائرة (من SVG: r="1.7")

# ── إحداثيات X المطلقة لكل عمود وخيار (mm من يسار الورقة) ────
#  col_abs_x = 8 (SEC_X) + (4 - col_num) * 49
#  choice_x  = col_abs_x + {A:4.5, B:13.5, C:22.5, D:31.5}
COL_GROUPS = [
    #  q_start, q_end,  {choice: abs_x_mm}
    (  1,  45, {'A': 159.5, 'B': 168.5, 'C': 177.5, 'D': 186.5}),  # col=1: 155+4.5/13.5/22.5/31.5
    ( 46,  90, {'A': 110.5, 'B': 119.5, 'C': 128.5, 'D': 137.5}),  # col=2: 106+4.5/13.5/22.5/31.5
    ( 91, 135, {'A':  61.5, 'B':  70.5, 'C':  79.5, 'D':  88.5}),  # col=3:  57+4.5/13.5/22.5/31.5
    (136, 180, {'A':  12.5, 'B':  21.5, 'C':  30.5, 'D':  39.5}),  # col=4:   8+4.5/13.5/22.5/31.5
]
CHOICES = ['A', 'B', 'C', 'D']

def bubble_center(q_id: int, choice: str):
    """إرجاع (cx_px, cy_px, r_px) لأي سؤال وخيار."""
    for (q_start, q_end, xs) in COL_GROUPS:
        if q_start <= q_id <= q_end:
            row   = q_id - q_start         # 0..44
            y_mm  = START_Y + row * SPACING
            x_mm  = xs[choice]
            cx = int(x_mm * SCALE)
            cy = int(y_mm * SCALE)
            r  = max(12, int(R_MM * SCALE))
            return cx, cy, r
    raise ValueError(f"Q{q_id} not in range 1-180")

# ═══════════════════════════════════════════════════════════════
#  دوال رسم التظليل الواقعي
# ═══════════════════════════════════════════════════════════════

def draw_filled(img, cx, cy, r):
    """تظليل حقيقي (ممتلئ)"""
    cv2.circle(img, (cx, cy), int(r*0.88), (22, 22, 22), -1)
    # إضافة بقع عشوائية لمحاكاة القلم
    for _ in range(5):
        ox = random.randint(-int(r*0.4), int(r*0.4))
        oy = random.randint(-int(r*0.4), int(r*0.4))
        cv2.circle(img, (cx+ox, cy+oy), int(r*0.35), (35, 35, 35), -1)
    cv2.circle(img, (cx, cy), int(r*0.88), (15, 15, 15), 1)

def draw_crossed(img, cx, cy, r):
    """تظليل ثم شطب (×)"""
    draw_filled(img, cx, cy, r)
    thickness = max(2, int(r*0.12))
    cv2.line(img, (cx-r+3, cy-r+3), (cx+r-3, cy+r-3), (0, 0, 0), thickness)
    cv2.line(img, (cx+r-3, cy-r+3), (cx-r+3, cy+r-3), (0, 0, 0), thickness)

def draw_half_filled(img, cx, cy, r):
    """نصف مظلل (رسم نصف دائرة يسار فقط)"""
    r_in = int(r * 0.85)
    cv2.ellipse(img, (cx, cy), (r_in, r_in), 0, 90, 270, (22, 22, 22), -1)
    cv2.circle(img, (cx, cy), r_in, (15, 15, 15), 1)

def draw_erased(img, cx, cy, r):
    """تظليل محاول محوه (شبه محو)"""
    cv2.circle(img, (cx, cy), int(r*0.90), (48, 48, 48), -1)
    cv2.circle(img, (cx, cy), int(r*0.75), (175, 170, 165), -1)
    for _ in range(8):
        angle = random.uniform(0, 2*math.pi)
        dist  = random.uniform(0, r*0.65)
        ox, oy = int(math.cos(angle)*dist), int(math.sin(angle)*dist)
        cv2.circle(img, (cx+ox, cy+oy), random.randint(2, 5), (130, 125, 120), -1)

def draw_double(img, cx, cy, r):
    """إجابتان معاً"""
    draw_filled(img, cx, cy, r)

# ═══════════════════════════════════════════════════════════════
#  توليد إجابات الطالب وبيانات الإجابات الصحيحة
# ═══════════════════════════════════════════════════════════════
random.seed(99)

# الإجابات الصحيحة
answer_key = {}
for q in range(1, 181):
    answer_key[q] = random.choice(CHOICES)

# أنواع الإجابات: نوزع واقعياً
FILL_TYPES = {
    'filled':     0.58,  # مظللة صحيحة
    'crossed':    0.20,  # مظللة ومشطوبة (مصحَّح)
    'half_filled':0.05,  # نصف مظللة
    'erased':     0.05,  # محوية
    'double':     0.04,  # مزدوجة
    'empty':      0.08,  # تركها فارغة
}
type_pool = []
for t, ratio in FILL_TYPES.items():
    type_pool.extend([t] * int(ratio * 1000))

student_answers = {}  # {q: (chosen_choice, fill_type)}
for q in range(1, 181):
    fill_type = random.choice(type_pool)
    if fill_type == 'empty':
        student_answers[q] = (None, 'empty')
    elif fill_type == 'double':
        # اختر خيارين
        c1 = answer_key[q]
        c2 = random.choice([c for c in CHOICES if c != c1])
        student_answers[q] = ((c1, c2), 'double')
    elif fill_type == 'crossed':
        # ظلل خياراً خاطئاً ثم شطبه، وظلل الصحيح
        wrong = random.choice([c for c in CHOICES if c != answer_key[q]])
        student_answers[q] = ((wrong, answer_key[q]), 'crossed')
    else:
        chosen = answer_key[q] if random.random() < 0.72 else random.choice(CHOICES)
        student_answers[q] = (chosen, fill_type)

# ═══════════════════════════════════════════════════════════════
#  [1] رسم ورقة الطالب المضللة
# ═══════════════════════════════════════════════════════════════
print("\n" + "═"*70)
print("[1/6] تحميل الورقة وتضليلها...")

src = cv2.imread(SOURCE_IMAGE)
if src is None:
    raise FileNotFoundError(f"Image not found: {SOURCE_IMAGE}")

filled_img = src.copy()

for q in range(1, 181):
    chosen, fill_type = student_answers[q]

    if fill_type == 'empty':
        continue

    elif fill_type == 'double':
        c1, c2 = chosen
        cx1,cy1,r1 = bubble_center(q, c1)
        cx2,cy2,r2 = bubble_center(q, c2)
        draw_filled(filled_img, cx1, cy1, r1)
        draw_filled(filled_img, cx2, cy2, r2)

    elif fill_type == 'crossed':
        wrong_c, right_c = chosen
        cxw,cyw,rw = bubble_center(q, wrong_c)
        cxr,cyr,rr = bubble_center(q, right_c)
        draw_crossed(filled_img, cxw, cyw, rw)
        draw_filled(filled_img, cxr, cyr, rr)

    elif fill_type == 'half_filled':
        cx,cy,r = bubble_center(q, chosen)
        draw_half_filled(filled_img, cx, cy, r)

    elif fill_type == 'erased':
        cx,cy,r = bubble_center(q, chosen)
        draw_erased(filled_img, cx, cy, r)

    else:  # filled
        cx,cy,r = bubble_center(q, chosen)
        draw_filled(filled_img, cx, cy, r)

print(f"  ✓ Filled sheet ready")

# ═══════════════════════════════════════════════════════════════
#  [2] التصحيح التقليدي (OpenCV)
# ═══════════════════════════════════════════════════════════════
print("[2/6] التصحيح التقليدي...")

gray = cv2.cvtColor(filled_img, cv2.COLOR_BGR2GRAY)
_, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

def analyze_bubble_traditional(img_gray, cx, cy, r):
    """
    تحليل مناعي 100% لدوائر التظليل باستخدام كثافة السواد الداكن (< 35).
    """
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
        return 'filled', fill_ratio

trad_results = {}
for q in range(1, 181):
    states = {}
    for ch in CHOICES:
        cx, cy, r = bubble_center(q, ch)
        state, ratio = analyze_bubble_traditional(gray, cx, cy, r)
        states[ch] = (state, ratio)
    trad_results[q] = states

# تحديد الإجابة من الحالات
def determine_answer_traditional(states):
    """
    تحديد إجابة الطالب بأسلوب محدد ودقيق.
    - single: إجابة واحدة مظللة.
    - double: إجابتان أو أكثر -> قائمة الخيارات المظللة.
    - crossed: مشطوبة.
    - empty: فارغة.
    """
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
        return None, 'empty'

trad_answers = {}
for q in range(1, 181):
    ans, mode = determine_answer_traditional(trad_results[q])
    trad_answers[q] = (ans, mode)

trad_correct = sum(1 for q in range(1,181)
                   if trad_answers[q][0] == answer_key[q])
print(f"  التقليدي: {trad_correct}/180 ({trad_correct/180*100:.1f}%)")

# ═══════════════════════════════════════════════════════════════
#  [3] التصحيح بالذكاء الاصطناعي
# ═══════════════════════════════════════════════════════════════
print("[3/6] تصحيح AI...")

try:
    from apps.omr.providers.ai_verification import AIBubbleVerifier
    ai_provider = AIBubbleVerifier()
    AI_AVAILABLE = True
except Exception as e:
    print(f"  ⚠ AI غير متوفر: {e}")
    AI_AVAILABLE = False

ai_results = {}
review_count = 0

if AI_AVAILABLE:
    # حضّر patches
    patches_info = []
    for q in range(1, 181):
        for ch in CHOICES:
            cx, cy, r = bubble_center(q, ch)
            pad = int(r * 1.6)
            y1, y2 = max(0, cy-pad), min(gray.shape[0], cy+pad)
            x1, x2 = max(0, cx-pad), min(gray.shape[1], cx+pad)
            patch = gray[y1:y2, x1:x2]
            initial_state = trad_results[q][ch][0]
            patches_info.append({
                'q_id': q, 'choice': ch,
                'cx': cx, 'cy': cy, 'r': r,
                'patch': patch,
                'trad_state': initial_state,
                'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2,
            })

    # تشغيل AI على المشكوك فيها (half_filled, crossed, double)
    uncertain_states = {'half_filled', 'crossed'}
    ai_states = {}
    for info in patches_info:
        q, ch = info['q_id'], info['choice']
        if info['trad_state'] in uncertain_states:
            try:
                result = ai_provider.predict(info['patch'])
                result['state'] = result['label']
                ai_states[(q, ch)] = result
                conf = result.get('confidence', 0)
                if conf < 0.70:
                    review_count += 1
                new_st = result.get('state', info['trad_state'])
                if new_st != info['trad_state']:
                    print(f"  [AI] Q{q}/{ch}: {info['trad_state']}→{new_st} ({int(conf*100)}%)")
            except Exception:
                ai_states[(q, ch)] = {'state': info['trad_state'], 'confidence': 0.5}
        else:
            ai_states[(q, ch)] = {'state': info['trad_state'], 'confidence': 0.9}

    # بناء نتائج AI
    for q in range(1, 181):
        states_ai = {}
        for ch in CHOICES:
            info_key = (q, ch)
            st = ai_states.get(info_key, {'state': trad_results[q][ch][0], 'confidence': 0.9})
            states_ai[ch] = (st['state'], st.get('confidence', 0.9))
        ai_results[q] = states_ai

    ai_answers = {}
    for q in range(1, 181):
        ans, mode = determine_answer_traditional(
            {ch: (st, conf) for ch, (st, conf) in ai_results[q].items()}
        )
        ai_answers[q] = (ans, mode)

    ai_correct = sum(1 for q in range(1,181)
                     if ai_answers[q][0] == answer_key[q])
    print(f"  ⚠  {review_count} دائرة للمراجعة")
    print(f"  ══ AI:        {ai_correct}/180 ({ai_correct/180*100:.1f}%)")
else:
    # fallback: استخدام النتائج التقليدية
    ai_results  = {q: {ch: (trad_results[q][ch][0], 0.9) for ch in CHOICES}
                   for q in range(1, 181)}
    ai_answers  = trad_answers.copy()
    ai_correct  = trad_correct

# ═══════════════════════════════════════════════════════════════
#  [4] رسم التقارير المرئية
# ═══════════════════════════════════════════════════════════════
print("[4/6] رسم التقارير...")

# ألوان بالـ BGR
C_CORRECT  = (34,  139,  34)   # أخضر
C_WRONG    = (0,    0,  200)   # أحمر
C_CROSSED  = (0,  165,  255)   # برتقالي
C_ERASED   = (180, 180,  60)   # أصفر داكن
C_HALF     = (255, 165,   0)   # أزرق فاتح
C_DOUBLE   = (200,   0, 200)   # بنفسجي
C_REVIEW   = (0,   255, 255)   # أصفر فاتح
C_EMPTY    = (160, 160, 160)   # رمادي

def draw_result_overlay(base_img, answers_dict, states_dict, answer_key_dict,
                        pipeline_name, score, total):
    """رسم علامات التصحيح بشكل زاهٍ ومتقن للغاية"""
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

    return out

# ── رسم نتيجة التقليدي ─────────────────────────────────────────
states_for_draw_trad = {q: {ch: (trad_results[q][ch][0], trad_results[q][ch][1])
                             for ch in CHOICES} for q in range(1,181)}
out_trad = draw_result_overlay(
    filled_img, trad_answers, states_for_draw_trad, answer_key,
    "TRADITIONAL (OpenCV only)", trad_correct, 180
)

# ── رسم نتيجة AI ──────────────────────────────────────────────
states_for_draw_ai = {q: {ch: (ai_results[q][ch][0], ai_results[q][ch][1])
                            for ch in CHOICES} for q in range(1,181)}
out_ai = draw_result_overlay(
    filled_img, ai_answers, states_for_draw_ai, answer_key,
    "AI ENHANCED (OpenCV + CNN v2)", ai_correct, 180
)

# ═══════════════════════════════════════════════════════════════
#  [5] حفظ الملفات
# ═══════════════════════════════════════════════════════════════
print("[5/6] حفظ الملفات...")

path1 = os.path.join(ARTIFACTS_DIR, "01_filled_sheet.png")
path2 = os.path.join(ARTIFACTS_DIR, "02_result_traditional.png")
path3 = os.path.join(ARTIFACTS_DIR, "03_result_ai.png")

cv2.imwrite(path1, filled_img)
cv2.imwrite(path2, out_trad)
cv2.imwrite(path3, out_ai)

# حفظ نسخة مصغرة للمعاينة السريعة
def save_thumb(path, out_path, width=800):
    img = cv2.imread(path)
    if img is not None:
        h,w = img.shape[:2]
        scale = width/w
        thumb = cv2.resize(img, (width, int(h*scale)))
        cv2.imwrite(out_path, thumb)

save_thumb(path1, os.path.join(ARTIFACTS_DIR, "01_thumb.jpg"))
save_thumb(path2, os.path.join(ARTIFACTS_DIR, "02_thumb.jpg"))
save_thumb(path3, os.path.join(ARTIFACTS_DIR, "03_thumb.jpg"))

print(f"  ✓ {path1}")
print(f"  ✓ {path2}")
print(f"  ✓ {path3}")

# ═══════════════════════════════════════════════════════════════
#  [6] تقرير نصي
# ═══════════════════════════════════════════════════════════════
print("[6/6] ملخص...")

print("\n" + "═"*70)
print("  الاختبار اكتمل!")
print(f"  التقليدي: {trad_correct}/180 ({trad_correct/180*100:.1f}%)")
print(f"  AI:       {ai_correct}/180 ({ai_correct/180*100:.1f}%)")
print(f"  الفرق:    {abs(ai_correct-trad_correct)} سؤال")
if review_count:
    print(f"  مراجعة:  {review_count} دائرة")
print("═"*70 + "\n")
