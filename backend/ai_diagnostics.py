"""
=============================================================================
OMR AI Diagnostics — تشخيص شامل للذكاء الاصطناعي
=============================================================================
يُنتج:
  1. جدول التدقيق الكامل (Q x choice → AI decision + entropy)
  2. خرائط Grad-CAM للدوائر الخاصة
  3. مقارنة القرارات التقليدي vs AI
  4. تقرير تتبع كامل (لماذا قال AI ما قاله)
=============================================================================
Run: python ai_diagnostics.py   (from backend/)
=============================================================================
"""

import sys, os, math
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, '.')
import django; django.setup()

import cv2, numpy as np

from apps.templates_engine.builder import TemplateBuilderService
from apps.omr.providers.ai_verification import AIBubbleVerifier, CLASS_NAMES
from apps.omr.providers.bubble_normalizer import BubbleNormalizer

# ─── Paths ────────────────────────────────────────────────────────────────────
STUDENT_PATH = "media/test/student_filled_sheet.png"
OUT_DIR      = "media/test/diagnostics"
os.makedirs(OUT_DIR, exist_ok=True)

DPI   = 300
SCALE = DPI / 25.4

# ─── Load template + image ────────────────────────────────────────────────────
builder   = TemplateBuilderService()
template  = builder.build_multigraphics_yemen_template('OMR_YEMEN_180')
student   = cv2.imread(STUDENT_PATH)
gray      = cv2.cvtColor(student, cv2.COLOR_BGR2GRAY)
verifier  = AIBubbleVerifier()
print(f"Image: {gray.shape}  |  Questions: {len(template.mcq_questions)}")

# ─── Ground truth ─────────────────────────────────────────────────────────────
import random; random.seed(42)
choices_list = ['1','2','3','4']
answer_key = {str(i): random.choice(choices_list) for i in range(1, 181)}
answer_key.update({'3':'2','7':'3','12':'2','18':'4','25':'1','30':'1',
                   '45':'3','60':'2','75':'4','90':'3',
                   '120':'1','150':'3','165':'2','178':'4'})
special_cases = {
    3:('empty',None),  7:('half','3'),    12:('crossed_then_other','2'),
    18:('erased_then_other','4'), 25:('double_fill',None),
    30:('crossed_then_other','1'), 45:('empty',None),
    60:('erased_then_other','2'), 75:('half','4'),
    90:('crossed_then_other','3'), 120:('erased_then_other','1'),
    150:('double_fill',None), 165:('empty',None), 178:('crossed_then_other','4')
}

truth = {}
for q in template.mcq_questions:
    q_id = q.question_id; correct = answer_key[str(q_id)]
    if q_id in special_cases:
        case_type, case_ans = special_cases[q_id]
        for c in q.choices:
            cl = c.choice
            if   case_type == 'empty': truth[(q_id,cl)] = 'empty'
            elif case_type == 'half':  truth[(q_id,cl)] = 'half_filled' if cl==case_ans else 'empty'
            elif case_type in ('crossed_then_other','erased_then_other'):
                wrong = next(x for x in ['1','2','3','4'] if x!=case_ans)
                ftype = 'crossed' if 'crossed' in case_type else 'erased'
                truth[(q_id,cl)] = ftype if cl==wrong else ('filled' if cl==case_ans else 'empty')
            elif case_type == 'double_fill':
                truth[(q_id,cl)] = 'filled' if cl in ['1','3'] else 'empty'
    else:
        for c in q.choices:
            truth[(q_id,c.choice)] = 'filled' if c.choice==correct else 'empty'

# ─── Run AI on every bubble ───────────────────────────────────────────────────
all_records = []   # (q_id, cl, true_label, ai_label, conf, entropy, dist)
crops_map   = {}   # (q_id, cl) → gray crop

for q in template.mcq_questions:
    for choice in q.choices:
        cl = choice.choice; q_id = q.question_id
        reg = choice.bubble_region
        bx  = int(reg.dx_mm*SCALE); by = int(reg.dy_mm*SCALE)
        bw  = int(reg.width_mm*SCALE); bh = int(reg.height_mm*SCALE)
        crop = gray[by:by+bh, bx:bx+bw]
        if crop.size == 0: continue
        crops_map[(q_id, cl)] = crop
        pred = verifier.predict(crop)
        true_label = truth.get((q_id, cl), 'empty')
        entropy = pred.get('entropy', AIBubbleVerifier.prediction_entropy(pred['distribution']))
        all_records.append((q_id, cl, true_label, pred['label'],
                            pred['confidence'], entropy, pred['distribution']))

# ─── 1. Accuracy Summary ─────────────────────────────────────────────────────
total   = len(all_records)
correct = sum(1 for r in all_records if r[2] == r[3])
print(f"\n{'='*72}")
print(f"  REAL-WORLD ACCURACY: {correct}/{total} = {correct/total:.2%}")
print(f"  Misclassified: {total - correct}")
print(f"{'='*72}")

print(f"\n  Per-class accuracy + avg entropy:")
for cls in CLASS_NAMES:
    cls_recs = [r for r in all_records if r[2] == cls]
    cls_ok   = [r for r in cls_recs if r[3] == cls]
    if cls_recs:
        avg_H = np.mean([r[5] for r in cls_recs])
        print(f"  {cls:<14}: {len(cls_ok):>3}/{len(cls_recs):>3} = "
              f"{len(cls_ok)/len(cls_recs):.1%}  |  avg_H={avg_H:.3f}")

# ─── 2. Entropy Analysis ─────────────────────────────────────────────────────
print(f"\n{'='*72}")
print("  ENTROPY ANALYSIS  (H=0 → certain, H=2.32 → max confusion for 5 classes)")
print(f"{'='*72}")
entropies = [r[5] for r in all_records]
print(f"  Min={min(entropies):.4f}  Max={max(entropies):.4f}  "
      f"Mean={np.mean(entropies):.4f}  Std={np.std(entropies):.4f}")

high_H = sorted([r for r in all_records if r[5] > 0.30], key=lambda x: -x[5])
print(f"  H>0.30 (uncertain): {len(high_H)} bubbles")
for q_id, cl, tl, al, conf, H, _ in high_H[:15]:
    match = '✓' if al==tl else '✗'
    print(f"    Q{q_id:>3} opt{cl} [{match}] TRUE={tl:<12} AI={al:<12} conf={conf:.0%} H={H:.3f}")

# ─── 3. AI vs Traditional Comparison Table ───────────────────────────────────
print(f"\n{'='*72}")
print("  AI DECISION AUDIT — Changes vs Traditional (Otsu threshold)")
print(f"{'='*72}")
print(f"  {'Q':>4} {'Opt':>3} {'True':>14} {'Traditional':>14} {'AI':>14} {'Conf':>6} {'H':>6} {'Effect'}")
print(f"  {'-'*75}")

changed_rows = []
for q in template.mcq_questions:
    for choice in q.choices:
        cl = choice.choice; q_id = q.question_id
        key = (q_id, cl)
        if key not in crops_map: continue
        crop = crops_map[key]
        _, otsu = cv2.threshold(crop, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        fill = cv2.countNonZero(otsu) / otsu.size
        trad = 'filled' if fill > 0.55 else ('empty' if fill < 0.25 else 'ambiguous')

        rec = next((r for r in all_records if r[0]==q_id and r[1]==cl), None)
        if rec is None: continue
        _, _, true_l, ai_l, conf, H, dist = rec

        if trad != ai_l:
            effect = ('✅ Better' if ai_l==true_l else ('❌ Worse' if trad==true_l else '~ Neutral'))
            changed_rows.append((q_id, cl, true_l, trad, ai_l, conf, H, effect))
            print(f"  Q{q_id:>3} opt{cl:>3} {true_l:>14} {trad:>14} {ai_l:>14} {conf:>5.0%} {H:>6.3f} {effect}")

better = sum(1 for r in changed_rows if '✅' in r[7])
worse  = sum(1 for r in changed_rows if '❌' in r[7])
print(f"\n  Changed: {len(changed_rows)}  |  Better: {better}  |  Worse: {worse}  |  Neutral: {len(changed_rows)-better-worse}")

# ─── 4. Grad-CAM Report ──────────────────────────────────────────────────────
print(f"\n{'='*72}")
print("  GRAD-CAM — CNN Attention Heatmaps")
print(f"{'='*72}")

special_keys = [
    (7,  '3', 'half_filled'),
    (12, '1', 'crossed'),
    (18, '1', 'erased'),
    (30, '1', 'filled'),
    (60, '1', 'erased'),
    (75, '4', 'half_filled'),
    (90, '1', 'crossed'),
    (1,  '1', 'filled'),
    (3,  '1', 'empty'),
    (25, '1', 'filled'),
    (25, '3', 'filled'),
    (150,'1', 'filled'),
]
valid_keys = [(q_id, cl, exp) for (q_id, cl, exp) in special_keys if (q_id, cl) in crops_map]

CAM_SZ = 96
COLS   = 4
ROWS   = math.ceil(len(valid_keys) / COLS)
CW     = CAM_SZ + 4
CH     = CAM_SZ + 36
cw_tot = COLS * CW + 30
ch_tot = ROWS * CH + 60
canvas = np.full((ch_tot, cw_tot, 3), (18, 18, 24), dtype=np.uint8)

cv2.putText(canvas, "GRAD-CAM: Where does the CNN look? (red=high attention)",
            (10, 28), cv2.FONT_HERSHEY_DUPLEX, 0.58, (240, 240, 255), 1, cv2.LINE_AA)

LABEL_COLORS = {
    'empty':       (160, 160, 160),
    'filled':      (50,  210,  50),
    'half_filled': (0,   160, 255),
    'erased':      (220, 180,   0),
    'crossed':     (0,   210, 220),
}

for idx, (q_id, cl, expected) in enumerate(valid_keys):
    crop = crops_map[(q_id, cl)]
    rec  = next((r for r in all_records if r[0]==q_id and r[1]==cl), None)
    if rec is None: continue
    _, _, true_l, ai_l, conf, H, dist = rec

    try:
        overlay = verifier.gradcam_overlay(crop)
        overlay = cv2.resize(overlay, (CAM_SZ, CAM_SZ), interpolation=cv2.INTER_LINEAR)
    except Exception as e:
        overlay = np.zeros((CAM_SZ, CAM_SZ, 3), dtype=np.uint8)
        print(f"  Grad-CAM error Q{q_id}o{cl}: {e}")

    row = idx // COLS; col_i = idx % COLS
    ox  = 10 + col_i * CW
    oy  = 48 + row * CH

    canvas[oy:oy+CAM_SZ, ox:ox+CAM_SZ] = overlay

    # Border color: green=correct, red=wrong
    bdr = (50, 220, 50) if ai_l == true_l else (50, 50, 220)
    cv2.rectangle(canvas, (ox-2, oy-2), (ox+CAM_SZ+1, oy+CAM_SZ+1), bdr, 2)

    # Labels below
    status = '✓' if ai_l == true_l else '✗'
    c1 = LABEL_COLORS.get(true_l, (200, 200, 200))
    c2 = LABEL_COLORS.get(ai_l,   (200, 200, 200))
    cv2.putText(canvas, f"Q{q_id}o{cl} TRUE:{true_l[:3].upper()}",
                (ox, oy+CAM_SZ+13), cv2.FONT_HERSHEY_SIMPLEX, 0.31, c1, 1, cv2.LINE_AA)
    cv2.putText(canvas, f"{status} AI:{ai_l[:3].upper()} c={conf:.0%} H={H:.2f}",
                (ox, oy+CAM_SZ+26), cv2.FONT_HERSHEY_SIMPLEX, 0.31, c2, 1, cv2.LINE_AA)

gcam_path = os.path.join(OUT_DIR, "gradcam_report.png")
cv2.imwrite(gcam_path, canvas)
print(f"  Saved: {gcam_path}")

# ─── 5. Confidence Distribution Chart ────────────────────────────────────────
print("  Building confidence chart...")

# Sort records by class then by confidence
sorted_recs = sorted(all_records, key=lambda r: (r[2], -r[4]))
bar_h  = 6
pad    = 1
img_h  = len(sorted_recs) * (bar_h + pad) + 80
img_w  = 900
chart  = np.full((img_h, img_w, 3), (12, 12, 16), dtype=np.uint8)

cv2.putText(chart, "Prediction Confidence per Bubble (sorted by class)",
            (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255,255,255), 1)
cv2.putText(chart, "Green bar = correct  |  Red bar = wrong  |  Yellow dot = entropy",
            (10, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (180,180,180), 1)

for i, (q_id, cl, true_l, ai_l, conf, H, dist) in enumerate(sorted_recs):
    y = 60 + i * (bar_h + pad)
    bar_len = int(conf * 400)
    col = (50, 210, 50) if ai_l == true_l else (50, 50, 220)
    cv2.rectangle(chart, (150, y), (150 + bar_len, y + bar_h), col, -1)
    # Entropy dot
    H_norm = min(H / 2.33, 1.0)
    ent_x  = 570 + int(H_norm * 200)
    ent_col = (0, 200, 255) if H < 0.3 else (0, 80, 255)
    cv2.circle(chart, (ent_x, y + bar_h//2), 2, ent_col, -1)
    # Label
    lc = LABEL_COLORS.get(true_l, (180,180,180))
    cv2.putText(chart, f"Q{q_id:>3}o{cl}", (5, y + bar_h - 1),
                cv2.FONT_HERSHEY_SIMPLEX, 0.23, lc, 1)
    cv2.putText(chart, f"{true_l[:3]}", (92, y + bar_h - 1),
                cv2.FONT_HERSHEY_SIMPLEX, 0.23, lc, 1)

# Axis labels
cv2.putText(chart, "0%", (150, img_h-10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150,150,150), 1)
cv2.putText(chart, "100%", (535, img_h-10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150,150,150), 1)
cv2.putText(chart, "H→", (570, img_h-10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,200,255), 1)

chart_path = os.path.join(OUT_DIR, "confidence_chart.png")
cv2.imwrite(chart_path, chart)
print(f"  Saved: {chart_path}")

print(f"\n{'='*72}")
print(f"  DIAGNOSTICS COMPLETE")
print(f"  Output: {OUT_DIR}/")
print(f"    gradcam_report.png    — Grad-CAM attention heatmaps")
print(f"    confidence_chart.png  — Confidence + entropy per bubble")
print(f"{'='*72}")
