<template>
  <div class="omr-workflow">

    <!-- ── Header ─────────────────────────────────────── -->
    <div class="workflow-header">
      <div class="header-inner">
        <div class="header-brand">
          <div class="brand-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="10"/>
              <path d="M8 12l3 3 5-5"/>
            </svg>
          </div>
          <div>
            <h1>نظام التصحيح الضوئي OMR</h1>
            <p>تصدير الورقة · تظليل الإجابات · رفع وتصحيح فوري</p>
          </div>
        </div>
        <div class="step-indicator">
          <div v-for="(s, i) in steps" :key="i"
               :class="['step-dot', { active: currentStep === i, done: currentStep > i }]"
               @click="currentStep > i && (currentStep = i)">
            <span class="dot-num">{{ i + 1 }}</span>
            <span class="dot-label">{{ s.label }}</span>
          </div>
          <div class="step-line">
            <div class="step-progress" :style="{ width: (currentStep / (steps.length - 1)) * 100 + '%' }"></div>
          </div>
        </div>
      </div>
    </div>

    <!-- ══════════════════════════════════════════════════ -->
    <!-- STEP 0: تصدير الورقة                              -->
    <!-- ══════════════════════════════════════════════════ -->
    <div v-if="currentStep === 0" class="step-panel">
      <div class="panel-card export-card">
        <div class="panel-title">
          <span class="title-icon">🖨️</span>
          الخطوة الأولى: تصدير ورقة الإجابة
        </div>
        <p class="panel-desc">اطبع ورقة الإجابة الرسمية بدقة 300 DPI على ورق A4.</p>

        <div class="export-preview">
          <div class="omr-sheet-thumb">
            <OmrSheetMultigraphics v-if="omrReady" class="sheet-svg" />
            <div v-else class="sheet-placeholder">
              <div class="placeholder-spin"></div>
              <span>جاري تحميل القالب…</span>
            </div>
          </div>
          <div class="export-actions">
            <div class="info-box">
              <div class="info-row"><span>الحجم:</span><strong>A4 — 210×297mm</strong></div>
              <div class="info-row"><span>الدقة:</span><strong>300 DPI</strong></div>
              <div class="info-row"><span>الأسئلة:</span><strong>180 سؤال (A/B/C/D)</strong></div>
              <div class="info-row"><span>الأعمدة:</span><strong>4 أعمدة RTL</strong></div>
            </div>
            <button class="btn-primary" @click="printSheet">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="6 9 6 2 18 2 18 9"/>
                <path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/>
                <rect x="6" y="14" width="12" height="8"/>
              </svg>
              طباعة الورقة
            </button>
            <button class="btn-outline" @click="currentStep = 1">
              الانتقال للخطوة التالية ←
            </button>
          </div>
        </div>

        <div class="instructions-grid">
          <div class="instr-card" v-for="ins in printInstructions" :key="ins.title">
            <span class="instr-icon">{{ ins.icon }}</span>
            <div><strong>{{ ins.title }}</strong><p>{{ ins.text }}</p></div>
          </div>
        </div>
      </div>
    </div>

    <!-- ══════════════════════════════════════════════════ -->
    <!-- STEP 1: رفع الورقة                                -->
    <!-- ══════════════════════════════════════════════════ -->
    <div v-if="currentStep === 1" class="step-panel">
      <div class="panel-card upload-card">
        <div class="panel-title">
          <span class="title-icon">📤</span>
          الخطوة الثانية: رفع الورقة المعبأة
        </div>
        <p class="panel-desc">امسح الورقة المعبأة ضوئياً بدقة 300 DPI ثم ارفعها هنا.</p>

        <!-- منطقة الرفع -->
        <div
          class="drop-zone"
          :class="{ 'drag-over': isDragging, 'has-file': uploadedFile }"
          @dragover.prevent="isDragging = true"
          @dragleave="isDragging = false"
          @drop.prevent="handleDrop"
          @click="$refs.fileInput.click()">
          <input ref="fileInput" type="file" accept="image/*,.pdf" hidden @change="handleFileChange"/>

          <div v-if="!uploadedFile" class="drop-prompt">
            <div class="drop-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                <polyline points="17 8 12 3 7 8"/>
                <line x1="12" y1="3" x2="12" y2="15"/>
              </svg>
            </div>
            <p class="drop-text">اسحب الصورة هنا أو <span class="drop-link">اضغط للاختيار</span></p>
            <p class="drop-hint">PNG · JPG · TIFF · PDF — الحد الأقصى 20MB</p>
          </div>

          <div v-else class="file-preview">
            <img v-if="previewUrl" :src="previewUrl" class="preview-img" alt="معاينة الورقة"/>
            <div class="file-info">
              <span class="file-name">{{ uploadedFile.name }}</span>
              <span class="file-size">{{ formatSize(uploadedFile.size) }}</span>
              <button class="btn-remove" @click.stop="removeFile">✕ حذف</button>
            </div>
          </div>
        </div>

        <!-- مفتاح الإجابات (اختياري) -->
        <div class="answer-key-section">
          <div class="key-header" @click="showKeyInput = !showKeyInput">
            <span>🗝️ مفتاح الإجابات <em>(اختياري — للتصحيح التلقائي)</em></span>
            <span class="toggle-icon">{{ showKeyInput ? '▲' : '▼' }}</span>
          </div>
          <div v-if="showKeyInput" class="key-body">
            <div class="key-grid">
              <div v-for="q in 180" :key="q" class="key-item">
                <label>{{ q }}</label>
                <select v-model="answerKey[q]">
                  <option value="">–</option>
                  <option v-for="c in ['A','B','C','D']" :key="c" :value="c">{{ c }}</option>
                </select>
              </div>
            </div>
            <div class="key-actions">
              <button class="btn-sm" @click="randomKey">توليد عشوائي</button>
              <button class="btn-sm btn-ghost" @click="clearKey">مسح</button>
            </div>
          </div>
        </div>

        <div class="step-footer">
          <button class="btn-outline" @click="currentStep = 0">← رجوع</button>
          <button class="btn-primary" :disabled="!uploadedFile || isGrading" @click="startGrading">
            <span v-if="isGrading" class="spinner"></span>
            {{ isGrading ? 'جاري التصحيح…' : '🚀 بدء التصحيح' }}
          </button>
        </div>

        <!-- شريط التقدم -->
        <div v-if="isGrading" class="progress-bar">
          <div class="progress-fill" :style="{ width: gradingProgress + '%' }"></div>
          <span>{{ gradingStatus }}</span>
        </div>
      </div>
    </div>

    <!-- ══════════════════════════════════════════════════ -->
    <!-- STEP 2: النتائج                                    -->
    <!-- ══════════════════════════════════════════════════ -->
    <div v-if="currentStep === 2" class="step-panel results-step">

      <!-- بطاقات الملخص -->
      <div class="summary-cards">
        <div class="sum-card score-card">
          <div class="sum-val">{{ result.score_percent }}%</div>
          <div class="sum-label">الدرجة الإجمالية</div>
          <div class="sum-sub">{{ result.score }} / {{ result.max_score }}</div>
        </div>
        <div class="sum-card correct-card">
          <div class="sum-val">{{ result.total_correct }}</div>
          <div class="sum-label">إجابات صحيحة</div>
        </div>
        <div class="sum-card wrong-card">
          <div class="sum-val">{{ result.total_wrong }}</div>
          <div class="sum-label">إجابات خاطئة</div>
        </div>
        <div class="sum-card empty-card">
          <div class="sum-val">{{ result.total_empty }}</div>
          <div class="sum-label">فارغة / غير مجاب</div>
        </div>
        <div class="sum-card time-card">
          <div class="sum-val">{{ result.processing_ms }}ms</div>
          <div class="sum-label">وقت المعالجة</div>
          <div class="sum-sub">AI تصحيح: {{ result.ai_corrections }} حالة</div>
        </div>
      </div>

      <div class="results-body">
        <!-- صورة الورقة المُعلَّقة -->
        <div class="annotated-panel">
          <div class="panel-title">🗺️ الورقة المُصحَّحة</div>
          <div class="annotated-wrap">
            <img v-if="annotatedUrl" :src="annotatedUrl" class="annotated-img" alt="الورقة المصححة" @click="isZoomed = true" title="انقر للتكبير" style="cursor: zoom-in;"/>
            <div v-else class="annotated-placeholder">جاري التحميل…</div>
          </div>
          <div class="legend">
            <span class="leg green">● إجابة صحيحة</span>
            <span class="leg red">● إجابة خاطئة</span>
            <span class="leg orange">● إجابة مزدوجة</span>
            <span class="leg blue">● تجريبي (بدون مفتاح)</span>
          </div>
        </div>

        <!-- جدول الأسئلة -->
        <div class="questions-panel">
          <div class="panel-title">📋 تفصيل الأسئلة</div>

          <div class="filter-tabs">
            <button v-for="f in filters" :key="f.key"
                    :class="['filter-btn', { active: activeFilter === f.key }]"
                    @click="activeFilter = f.key">
              {{ f.label }} <span class="filter-count">{{ filterCount(f.key) }}</span>
            </button>
          </div>

          <div class="questions-table">
            <div class="tbl-header">
              <span>رقم السؤال</span>
              <span>إجابة الطالب</span>
              <span>الإجابة الصحيحة</span>
              <span>الحالة</span>
            </div>
            <div
              v-for="q in filteredQuestions"
              :key="q.q"
              :class="['tbl-row', rowClass(q)]">
              <span class="q-num">{{ q.q }}</span>
              <span class="q-marked" :class="'choice-' + q.marked">{{ q.marked || '—' }}</span>
              <span class="q-correct" :class="'choice-' + q.correct">{{ q.correct || '—' }}</span>
              <span class="q-status">
                <span :class="['status-badge', statusClass(q)]">{{ statusLabel(q) }}</span>
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- أزرار الإجراءات -->
      <div class="result-actions">
        <button class="btn-outline" @click="resetWorkflow">🔄 ورقة جديدة</button>
        <button class="btn-primary" @click="printResult">🖨️ طباعة النتيجة</button>
        <button class="btn-outline" @click="downloadJSON">⬇️ تصدير JSON</button>
      </div>
    </div>

    <!-- نافذة التكبير -->
    <div v-if="isZoomed" class="zoom-modal" @click="closeZoom" @wheel.prevent="handleZoom">
      <div class="zoom-toolbar" @click.stop>
        <button class="z-btn" @click="zoomLevel = Math.max(zoomLevel - 0.5, 0.5)">➖ تصغير</button>
        <span class="z-level">{{ Math.round(zoomLevel * 100) }}%</span>
        <button class="z-btn" @click="zoomLevel = Math.min(zoomLevel + 0.5, 10)">➕ تكبير</button>
        <button class="z-btn close-btn" @click="closeZoom">✕ إغلاق</button>
      </div>
      <div class="zoom-content" @click.stop>
        <img :src="annotatedUrl" class="zoom-img" alt="الورقة المصححة مكبرة" :style="{ width: `${zoomLevel * 80}vw` }" />
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'

// ── الحالة ──────────────────────────────────────────────────
const currentStep   = ref(0)
const omrReady      = ref(true)
const uploadedFile  = ref(null)
const previewUrl    = ref(null)
const isDragging    = ref(false)
const showKeyInput  = ref(false)
const isGrading     = ref(false)
const gradingProgress = ref(0)
const gradingStatus = ref('')
const result        = ref(null)
const annotatedUrl  = ref(null)
const activeFilter  = ref('all')
const answerKey     = ref({})
const isZoomed      = ref(false)
const zoomLevel     = ref(1)

function handleZoom(e) {
  if (!isZoomed.value) return
  const step = 0.2
  if (e.deltaY < 0) zoomLevel.value = Math.min(zoomLevel.value + step, 10)
  else zoomLevel.value = Math.max(zoomLevel.value - step, 0.5)
}

function closeZoom() {
  isZoomed.value = false
  zoomLevel.value = 1
}

const steps = [
  { label: 'تصدير الورقة' },
  { label: 'رفع الورقة' },
  { label: 'النتائج' },
]

const filters = [
  { key: 'all',     label: 'الكل' },
  { key: 'correct', label: '✅ صحيحة' },
  { key: 'wrong',   label: '❌ خاطئة' },
  { key: 'empty',   label: '◯ فارغة' },
  { key: 'double',  label: '⚠️ مزدوجة' },
]

const printInstructions = [
  { icon: '📄', title: 'ورق A4 أبيض',  text: 'استخدم ورق أبيض عادي مقاس A4.' },
  { icon: '🖨️', title: 'دقة 300 DPI',  text: 'تأكد من ضبط الطابعة على 300 DPI.' },
  { icon: '✏️', title: 'قلم 2B أسود',  text: 'استخدم قلم رصاص 2B لتظليل الإجابات.' },
  { icon: '🔲', title: 'لا تطوِ الورقة', text: 'احتفظ بالورقة مستقيمة عند المسح الضوئي.' },
]

// ── وظائف رفع الملف ─────────────────────────────────────────
function handleDrop(e) {
  isDragging.value = false
  const file = e.dataTransfer.files[0]
  if (file) setFile(file)
}
function handleFileChange(e) {
  const file = e.target.files[0]
  if (file) setFile(file)
}
function setFile(file) {
  uploadedFile.value = file
  if (file.type.startsWith('image/')) {
    const reader = new FileReader()
    reader.onload = (e) => { previewUrl.value = e.target.result }
    reader.readAsDataURL(file)
  } else {
    previewUrl.value = null
  }
}
function removeFile() {
  uploadedFile.value = null
  previewUrl.value   = null
}
function formatSize(bytes) {
  if (bytes > 1048576) return (bytes / 1048576).toFixed(1) + ' MB'
  return (bytes / 1024).toFixed(0) + ' KB'
}

// ── مفتاح الإجابات ──────────────────────────────────────────
function randomKey() {
  const choices = ['A', 'B', 'C', 'D']
  for (let q = 1; q <= 180; q++) {
    answerKey.value[q] = choices[Math.floor(Math.random() * 4)]
  }
}
function clearKey() {
  answerKey.value = {}
}

// ── التصحيح ─────────────────────────────────────────────────
async function startGrading() {
  if (!uploadedFile.value) return
  isGrading.value = true
  gradingProgress.value = 0
  gradingStatus.value   = 'جاري الممر الأول (OpenCV)…'

  // محاكاة تقدم
  const progressTimer = setInterval(() => {
    if (gradingProgress.value < 70) gradingProgress.value += 10
    else if (gradingProgress.value < 90) {
      gradingProgress.value += 5
      gradingStatus.value = 'جاري الممر الثاني (AI Verifier)…'
    }
  }, 300)

  try {
    const form = new FormData()
    form.append('sheet_image', uploadedFile.value)

    // إرفاق مفتاح الإجابات إذا وُجد
    const keyEntries = Object.entries(answerKey.value).filter(([, v]) => v)
    if (keyEntries.length > 0) {
      const keyObj = {}
      keyEntries.forEach(([k, v]) => { keyObj[k] = v })
      form.append('answer_key', JSON.stringify(keyObj))
    }

    const resp = await fetch('/api/v1/omr/grade/', { method: 'POST', body: form })
    if (!resp.ok) throw new Error(`خطأ HTTP ${resp.status}`)
    const data = await resp.json()

    clearInterval(progressTimer)
    gradingProgress.value = 100
    gradingStatus.value   = 'اكتمل التصحيح!'

    result.value = data

    // تحويل صورة base64 إلى URL
    if (data.annotated_image) {
      annotatedUrl.value = 'data:image/png;base64,' + data.annotated_image
    }

    setTimeout(() => {
      isGrading.value = false
      currentStep.value = 2
    }, 600)

  } catch (err) {
    clearInterval(progressTimer)
    isGrading.value = false
    alert('خطأ في التصحيح: ' + err.message)
  }
}

// ── فلترة الأسئلة ───────────────────────────────────────────
const filteredQuestions = computed(() => {
  if (!result.value) return []
  const qs = result.value.questions
  switch (activeFilter.value) {
    case 'correct': return qs.filter(q => q.is_correct === true)
    case 'wrong':   return qs.filter(q => q.is_correct === false)
    case 'empty':   return qs.filter(q => q.mode === 'empty')
    case 'double':  return qs.filter(q => q.mode === 'double')
    default:        return qs
  }
})

function filterCount(key) {
  if (!result.value) return 0
  const qs = result.value.questions
  switch (key) {
    case 'all':     return qs.length
    case 'correct': return qs.filter(q => q.is_correct === true).length
    case 'wrong':   return qs.filter(q => q.is_correct === false).length
    case 'empty':   return qs.filter(q => q.mode === 'empty').length
    case 'double':  return qs.filter(q => q.mode === 'double').length
    default: return 0
  }
}

function rowClass(q) {
  if (q.is_correct === true)  return 'row-correct'
  if (q.is_correct === false) return 'row-wrong'
  if (q.mode === 'double')    return 'row-double'
  return 'row-empty'
}
function statusClass(q) {
  if (q.is_correct === true)  return 'badge-correct'
  if (q.is_correct === false) return 'badge-wrong'
  if (q.mode === 'double')    return 'badge-double'
  return 'badge-empty'
}
function statusLabel(q) {
  if (q.is_correct === true)  return '✅ صحيح'
  if (q.is_correct === false) return '❌ خاطئ'
  if (q.mode === 'double')    return '⚠️ مزدوج'
  if (q.mode === 'crossed_only') return '✗ مشطوب'
  return '◯ فارغ'
}

// ── إجراءات النتائج ─────────────────────────────────────────
function resetWorkflow() {
  currentStep.value = 1
  uploadedFile.value = null
  previewUrl.value   = null
  result.value       = null
  annotatedUrl.value = null
  gradingProgress.value = 0
}
function printSheet() { window.print() }
function printResult() { window.print() }
function downloadJSON() {
  if (!result.value) return
  const blob = new Blob([JSON.stringify(result.value, null, 2)], { type: 'application/json' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `omr_result_${Date.now()}.json`
  a.click()
}
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;900&display=swap');

* { box-sizing: border-box; margin: 0; padding: 0; }

.omr-workflow {
  font-family: 'Tajawal', sans-serif;
  direction: rtl;
  min-height: 100vh;
  background: #0f1117;
  color: #e8eaf0;
}

/* ── Header ─────────────────────────────────────────────── */
.workflow-header {
  background: linear-gradient(135deg, #1a1f2e 0%, #1e2840 100%);
  border-bottom: 1px solid rgba(100,140,255,0.15);
  padding: 1.5rem 2rem;
  position: sticky; top: 0; z-index: 100;
  backdrop-filter: blur(10px);
}
.header-inner {
  max-width: 1400px; margin: 0 auto;
  display: flex; align-items: center; justify-content: space-between; gap: 2rem;
  flex-wrap: wrap;
}
.header-brand { display: flex; align-items: center; gap: 1rem; }
.brand-icon {
  width: 48px; height: 48px;
  background: linear-gradient(135deg, #4f8ef7, #6c63ff);
  border-radius: 12px; display: flex; align-items: center; justify-content: center;
  box-shadow: 0 4px 20px rgba(79,142,247,0.4);
}
.brand-icon svg { width: 26px; height: 26px; color: white; }
.header-brand h1 { font-size: 1.2rem; font-weight: 700; color: #e8eaf0; }
.header-brand p  { font-size: 0.8rem; color: #8892b0; margin-top: 2px; }

/* Step indicator */
.step-indicator {
  display: flex; align-items: center; gap: 0; position: relative; min-width: 340px;
}
.step-line {
  position: absolute; bottom: -8px; left: 10%; right: 10%;
  height: 3px; background: #2a2f42; border-radius: 4px;
}
.step-progress {
  height: 100%; background: linear-gradient(90deg,#4f8ef7,#6c63ff);
  border-radius: 4px; transition: width .5s ease;
}
.step-dot {
  display: flex; flex-direction: column; align-items: center;
  gap: 4px; flex: 1; cursor: default; transition: all .3s;
}
.step-dot.done { cursor: pointer; }
.dot-num {
  width: 32px; height: 32px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: .85rem;
  background: #2a2f42; color: #8892b0;
  border: 2px solid #3a4060; transition: all .3s;
}
.step-dot.active .dot-num { background: linear-gradient(135deg,#4f8ef7,#6c63ff); color:#fff; border-color:#4f8ef7; box-shadow: 0 0 16px rgba(79,142,247,.5); }
.step-dot.done .dot-num   { background: #1a4a2e; color:#4caf82; border-color:#4caf82; }
.dot-label { font-size: .72rem; color: #8892b0; white-space: nowrap; }
.step-dot.active .dot-label { color: #4f8ef7; font-weight: 600; }

/* ── Step panels ─────────────────────────────────────────── */
.step-panel { max-width: 1400px; margin: 0 auto; padding: 2rem; }
.panel-card {
  background: #161b2e;
  border: 1px solid rgba(100,140,255,0.1);
  border-radius: 20px; padding: 2rem;
  box-shadow: 0 8px 40px rgba(0,0,0,.4);
}
.panel-title {
  font-size: 1.2rem; font-weight: 700; color: #cdd6f4;
  margin-bottom: .5rem; display: flex; align-items: center; gap: .5rem;
}
.title-icon { font-size: 1.4rem; }
.panel-desc { color: #8892b0; font-size: .9rem; margin-bottom: 1.5rem; }

/* ── Export step ─────────────────────────────────────────── */
.export-preview { display: flex; gap: 2rem; align-items: flex-start; flex-wrap: wrap; margin-bottom: 2rem; }
.omr-sheet-thumb {
  flex: 0 0 auto; width: 200px;
  background: #fff; border-radius: 10px; overflow: hidden;
  box-shadow: 0 4px 20px rgba(0,0,0,.5);
  aspect-ratio: 210/297;
  display: flex; align-items: center; justify-content: center;
}
.sheet-svg { width: 100%; height: 100%; }
.sheet-placeholder, .sheet-fallback {
  display: flex; flex-direction: column; align-items: center; gap: .5rem;
  color: #8892b0; font-size: .8rem; padding: 1rem;
}
.placeholder-spin {
  width: 24px; height: 24px; border: 3px solid #2a2f42;
  border-top-color: #4f8ef7; border-radius: 50%; animation: spin 1s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

.export-actions { flex: 1; display: flex; flex-direction: column; gap: 1rem; min-width: 240px; }
.info-box { background: #0d1020; border-radius: 12px; padding: 1rem; border: 1px solid #2a2f42; }
.info-row { display: flex; justify-content: space-between; padding: .35rem 0; font-size: .85rem; color: #8892b0; border-bottom: 1px solid #1e2035; }
.info-row:last-child { border: none; }
.info-row strong { color: #cdd6f4; }

.instructions-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px,1fr)); gap: 1rem; }
.instr-card {
  background: #0d1020; border-radius: 12px; padding: 1rem;
  border: 1px solid #2a2f42; display: flex; gap: .75rem; align-items: flex-start;
}
.instr-icon { font-size: 1.4rem; }
.instr-card strong { display: block; color: #cdd6f4; margin-bottom: .3rem; font-size: .9rem; }
.instr-card p { color: #8892b0; font-size: .8rem; line-height: 1.5; }

/* ── Upload step ─────────────────────────────────────────── */
.drop-zone {
  border: 2px dashed #3a4060; border-radius: 16px; padding: 2rem;
  text-align: center; cursor: pointer; transition: all .3s; min-height: 200px;
  display: flex; align-items: center; justify-content: center;
  background: rgba(79,142,247,.03); margin-bottom: 1.5rem;
}
.drop-zone.drag-over { border-color: #4f8ef7; background: rgba(79,142,247,.08); }
.drop-zone.has-file  { border-color: #4caf82; border-style: solid; background: rgba(76,175,130,.04); }
.drop-icon { margin: 0 auto 1rem; width: 56px; height: 56px; color: #4f8ef7; }
.drop-icon svg { width: 100%; height: 100%; }
.drop-text { color: #8892b0; font-size: 1rem; margin-bottom: .3rem; }
.drop-link { color: #4f8ef7; font-weight: 600; }
.drop-hint { color: #5a6480; font-size: .78rem; }
.file-preview { width: 100%; display: flex; flex-direction: column; align-items: center; gap: 1rem; }
.preview-img { max-height: 240px; max-width: 100%; border-radius: 8px; box-shadow: 0 4px 20px rgba(0,0,0,.5); }
.file-info { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; justify-content: center; }
.file-name { color: #cdd6f4; font-size: .9rem; }
.file-size { color: #8892b0; font-size: .8rem; }
.btn-remove { background: rgba(220,50,50,.15); color: #f47070; border: 1px solid rgba(220,50,50,.3); border-radius: 8px; padding: .3rem .7rem; cursor: pointer; font-size: .8rem; }
.btn-remove:hover { background: rgba(220,50,50,.25); }

/* answer key */
.answer-key-section { border: 1px solid #2a2f42; border-radius: 12px; overflow: hidden; margin-bottom: 1.5rem; }
.key-header { padding: .9rem 1.2rem; display: flex; justify-content: space-between; cursor: pointer; background: #0d1020; color: #8892b0; font-size: .9rem; }
.key-header:hover { background: #12172a; }
.toggle-icon { color: #4f8ef7; }
.key-body { padding: 1rem 1.2rem; background: #0a0e1a; }
.key-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(60px, 1fr)); gap: .4rem; max-height: 280px; overflow-y: auto; }
.key-item { display: flex; flex-direction: column; align-items: center; gap: .25rem; }
.key-item label { font-size: .65rem; color: #8892b0; }
.key-item select { background: #1a1f2e; border: 1px solid #2a2f42; color: #cdd6f4; border-radius: 6px; padding: .2rem; font-size: .75rem; width: 100%; }
.key-actions { display: flex; gap: .5rem; margin-top: .75rem; }

/* progress */
.progress-bar { margin-top: 1rem; background: #0d1020; border-radius: 8px; padding: .6rem 1rem; display: flex; align-items: center; gap: 1rem; }
.progress-fill { height: 6px; background: linear-gradient(90deg, #4f8ef7, #6c63ff); border-radius: 4px; transition: width .4s; }
.progress-bar span { color: #8892b0; font-size: .8rem; flex: 1; white-space: nowrap; }

/* ── Results step ──────────────────────────────────────────── */
.summary-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
.sum-card {
  border-radius: 16px; padding: 1.5rem 1rem; text-align: center;
  border: 1px solid rgba(255,255,255,.07);
  background: #161b2e;
}
.score-card   { border-top: 3px solid #4f8ef7; }
.correct-card { border-top: 3px solid #4caf82; }
.wrong-card   { border-top: 3px solid #f47070; }
.empty-card   { border-top: 3px solid #8892b0; }
.time-card    { border-top: 3px solid #c97aff; }

.sum-val { font-size: 2rem; font-weight: 900; color: #cdd6f4; }
.score-card .sum-val   { color: #4f8ef7; }
.correct-card .sum-val { color: #4caf82; }
.wrong-card .sum-val   { color: #f47070; }
.time-card .sum-val    { color: #c97aff; font-size: 1.2rem; margin-top: .4rem; }
.sum-label { color: #8892b0; font-size: .8rem; margin-top: .3rem; }
.sum-sub   { color: #5a6480; font-size: .72rem; margin-top: .2rem; }

.results-body { display: grid; grid-template-columns: 1fr 1.4fr; gap: 1.5rem; }
@media (max-width: 900px) { .results-body { grid-template-columns: 1fr; } }

.annotated-panel, .questions-panel {
  background: #161b2e; border: 1px solid rgba(100,140,255,.1);
  border-radius: 16px; padding: 1.5rem;
}
.annotated-wrap { margin: 1rem 0; border-radius: 10px; overflow: hidden; max-height: 600px; overflow-y: auto; }
.annotated-img { width: 100%; border-radius: 8px; }
.annotated-placeholder { color: #8892b0; text-align: center; padding: 2rem; }
.legend { display: flex; flex-wrap: wrap; gap: .5rem 1.2rem; font-size: .75rem; }
.leg { display: flex; align-items: center; gap: .3rem; color: #8892b0; }
.leg.green { color: #4caf82; }
.leg.red   { color: #f47070; }
.leg.orange{ color: #ff9800; }
.leg.blue  { color: #4f8ef7; }

/* table */
.filter-tabs { display: flex; gap: .4rem; flex-wrap: wrap; margin: 1rem 0; }
.filter-btn { background: #0d1020; border: 1px solid #2a2f42; color: #8892b0; padding: .4rem .9rem; border-radius: 20px; cursor: pointer; font-size: .78rem; font-family: inherit; transition: all .2s; }
.filter-btn:hover   { border-color: #4f8ef7; color: #cdd6f4; }
.filter-btn.active  { background: rgba(79,142,247,.15); border-color: #4f8ef7; color: #4f8ef7; }
.filter-count { font-size: .7rem; opacity: .7; margin-right: .2rem; }

.questions-table { max-height: 480px; overflow-y: auto; border-radius: 10px; border: 1px solid #2a2f42; }
.tbl-header { display: grid; grid-template-columns: 60px 1fr 1fr 1fr; gap: .5rem; padding: .6rem 1rem; background: #0d1020; font-size: .75rem; color: #8892b0; font-weight: 600; position: sticky; top: 0; }
.tbl-row    { display: grid; grid-template-columns: 60px 1fr 1fr 1fr; gap: .5rem; padding: .55rem 1rem; border-top: 1px solid #1e2035; font-size: .82rem; align-items: center; transition: background .15s; }
.tbl-row:hover { background: rgba(79,142,247,.05); }
.row-correct { background: rgba(76,175,130,.04); }
.row-wrong   { background: rgba(244,112,112,.04); }
.row-double  { background: rgba(255,152,0,.04); }
.q-num { color: #8892b0; font-weight: 600; }
.q-marked, .q-correct { font-weight: 700; font-size: .9rem; }
.choice-A { color: #4f8ef7; }
.choice-B { color: #c97aff; }
.choice-C { color: #ff9800; }
.choice-D { color: #4caf82; }
.status-badge { border-radius: 20px; padding: .2rem .6rem; font-size: .72rem; font-weight: 600; }
.badge-correct { background: rgba(76,175,130,.15); color: #4caf82; }
.badge-wrong   { background: rgba(244,112,112,.15); color: #f47070; }
.badge-double  { background: rgba(255,152,0,.15); color: #ff9800; }
.badge-empty   { background: rgba(136,146,176,.1); color: #8892b0; }

/* ── Shared buttons ─────────────────────────────────────────── */
.btn-primary {
  background: linear-gradient(135deg, #4f8ef7, #6c63ff);
  color: white; border: none; border-radius: 12px; padding: .8rem 1.5rem;
  font-size: .9rem; font-weight: 600; cursor: pointer; font-family: inherit;
  display: flex; align-items: center; gap: .5rem; justify-content: center;
  transition: all .3s; box-shadow: 0 4px 20px rgba(79,142,247,.3);
}
.btn-primary:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 6px 28px rgba(79,142,247,.5); }
.btn-primary:disabled { opacity: .5; cursor: not-allowed; }
.btn-primary svg { width: 18px; height: 18px; }

.btn-outline {
  background: transparent; color: #4f8ef7;
  border: 1px solid #4f8ef7; border-radius: 12px; padding: .8rem 1.5rem;
  font-size: .9rem; font-weight: 600; cursor: pointer; font-family: inherit;
  transition: all .3s;
}
.btn-outline:hover { background: rgba(79,142,247,.1); }

.btn-sm { background: #1a1f2e; border: 1px solid #3a4060; color: #8892b0; border-radius: 8px; padding: .3rem .8rem; font-size: .78rem; cursor: pointer; font-family: inherit; }
.btn-sm:hover { border-color: #4f8ef7; color: #4f8ef7; }
.btn-ghost { background: transparent; }

.step-footer { display: flex; gap: 1rem; justify-content: space-between; margin-top: 1.5rem; }
.result-actions { display: flex; gap: 1rem; flex-wrap: wrap; margin-top: 1.5rem; justify-content: center; }

.spinner {
  width: 16px; height: 16px; border: 2px solid rgba(255,255,255,.3);
  border-top-color: white; border-radius: 50%; animation: spin 1s linear infinite;
}

/* Scrollbar */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #0d1020; }
::-webkit-scrollbar-thumb { background: #2a2f42; border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: #3a4060; }

/* نافذة التكبير العميق */
.zoom-modal { position: fixed; inset: 0; background: rgba(10, 13, 28, 0.95); z-index: 9999; display: flex; flex-direction: column; backdrop-filter: blur(8px); cursor: zoom-out; overflow: hidden; }
.zoom-toolbar { display: flex; align-items: center; justify-content: center; gap: 1.5rem; padding: 1rem; background: rgba(0,0,0,0.5); z-index: 10000; cursor: default; }
.z-btn { background: #2a2f42; border: 1px solid #4f8ef7; color: white; border-radius: 8px; padding: 8px 16px; cursor: pointer; font-family: inherit; font-weight: bold; transition: all 0.2s; }
.z-btn:hover { background: #4f8ef7; }
.z-btn.close-btn { background: #e03131; border-color: #e03131; margin-right: 2rem; }
.z-btn.close-btn:hover { background: #ff6b6b; }
.z-level { color: #fff; font-weight: bold; font-size: 1.2rem; min-width: 60px; text-align: center; }
.zoom-content { flex: 1; display: flex; align-items: flex-start; justify-content: center; overflow: auto; padding: 2rem; width: 100%; height: 100%; }
.zoom-img { height: auto; max-width: none; max-height: none; border-radius: 12px; box-shadow: 0 20px 50px rgba(0,0,0,0.5); transition: width 0.1s ease-out; }
</style>
