<template>
  <div class="detail-container">
    <div class="topbar">
      <div>
        <h1 class="page-title">تفاصيل تصحيح الورقة</h1>
        <p class="page-subtitle">عرض وتحليل نتائج خط المعالجة الهجين والتحقق بالذكاء الاصطناعي</p>
      </div>
      <router-link to="/submissions" class="btn btn-secondary">← العودة للأوراق</router-link>
    </div>

    <div v-if="submission" class="content-grid">
      <!-- Right Side: Sheet Image & Visual Overlay Inspector -->
      <div class="card image-card">
        <div class="section-header">
          <h3>ورقة الإجابة المصححة</h3>
          <span class="badge badge-success" v-if="submission.aligned_image" style="display: inline-flex; align-items: center; gap: 4px;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" style="width: 12px; height: 12px;">
              <polyline points="20 6 9 17 4 12"/>
            </svg>
            تم إسقاط المنظور ومحاذاة الورقة
          </span>
          <span class="badge badge-warning" v-else style="display: inline-flex; align-items: center; gap: 4px;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width: 12px; height: 12px;">
              <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>
            </svg>
            صورة أصلية غير محاذية
          </span>
          <button class="btn btn-sm btn-secondary" @click="showOverlays = !showOverlays" style="margin-right: auto; margin-left: 10px;">
            {{ showOverlays ? '👁️ إخفاء التظليل' : '👁️ إظهار التظليل' }}
          </button>
        </div>

        <div class="visualizer-wrapper">
          <div class="image-relative-container">
            <img 
              :src="getMediaUrl(submission.aligned_image || submission.original_image)" 
              alt="Student Sheet" 
              class="sheet-img"
              ref="sheetImgRef"
            />
            
            <!-- Absolute bubble overlays mapped onto the image -->
            <template v-if="showOverlays">
              <div 
                v-for="q in mcqQuestions" 
                :key="'overlay-' + q.question_id"
              >
                <div 
                  v-for="choice in getChoicesForQuestion(q.question_id)" 
                  :key="'choice-' + choice.bubble_id"
                  class="image-bubble-overlay"
                  :class="getOverlayClass(q, choice.choice)"
                  :style="getOverlayStyle(choice.bubble_region)"
                  :title="'سؤال ' + q.question_id + ' - خيار ' + choice.choice"
                  @mouseenter="hoveredQ = q.question_id"
                  @mouseleave="hoveredQ = null"
                >
                  <span class="overlay-letter">{{ choice.choice }}</span>
                </div>
              </div>
            </template>
          </div>
        </div>
      </div>

      <!-- Left Side: Grading Results, Pipeline & AI Logs -->
      <div class="details-panel">
        <!-- Stats Summary Card -->
        <div class="stats-grid">
          <div class="stat-card" style="--accent-color: #10b981;">
            <div class="stat-value">{{ submission.total_score ?? '—' }}</div>
            <div class="stat-label">الدرجة الإجمالية</div>
          </div>
          <div class="stat-card" style="--accent-color: var(--accent);">
            <div class="stat-value">{{ submission.overall_confidence ? (submission.overall_confidence * 100).toFixed(0) + '%' : '—' }}</div>
            <div class="stat-label">مؤشر الثقة الإجمالي</div>
          </div>
          <div class="stat-card" style="--accent-color: #3b82f6;">
            <div class="stat-value">{{ submission.processing_time_ms ? (submission.processing_time_ms / 1000).toFixed(2) + 's' : '—' }}</div>
            <div class="stat-label">زمن المعالجة</div>
          </div>
        </div>

        <!-- Student & Exam Details -->
        <div class="card info-card">
          <div class="section-header">
            <h3>بيانات الطالب والاختبار</h3>
          </div>
          <div class="grid-2">
            <div class="info-row">
              <span class="label">اسم الطالب:</span>
              <span class="value font-medium">{{ submission.student_name || 'غير محدد (البحث بالباركود)' }}</span>
            </div>
            <div class="info-row">
              <span class="label">اسم الاختبار:</span>
              <span class="value font-medium">{{ submission.exam_name }}</span>
            </div>
          </div>
          <div class="grid-2 mt-sm">
            <div class="info-row">
              <span class="label">حالة الورقة:</span>
              <span :class="statusBadge(submission.status)">{{ statusLabel(submission.status) }}</span>
            </div>
            <div class="info-row" v-if="submission.layout_result?.data?.barcode_value">
              <span class="label">الباركود المستخرج:</span>
              <span class="value font-mono code-val">{{ submission.layout_result.data.barcode_value }}</span>
            </div>
          </div>
        </div>

        <!-- Stepper: Pipeline execution steps -->
        <div class="card pipeline-card">
          <div class="section-header">
            <h3>خطوات المعالجة الهجينة (Pipeline)</h3>
          </div>
          <div class="pipeline-stepper">
            <!-- Alignment Step -->
            <div class="step" :class="getStepClass('alignment_result')">
              <div class="step-icon">1</div>
              <div class="step-content">
                <div class="step-title">المحاذاة الهندسية (Perspective Alignment)</div>
                <div class="step-desc" v-if="submission.alignment_result">
                  تمت المحاذاة باستخدام علامات الارتكاز الأربعة في {{ (submission.alignment_result.time_taken_ms || 140).toFixed(0) }} مللي ثانية
                </div>
              </div>
            </div>

            <!-- Layout Step -->
            <div class="step" :class="getStepClass('layout_result')">
              <div class="step-icon">2</div>
              <div class="step-content">
                <div class="step-title">تحديد الهيكل والمناطق (Layout Mapping)</div>
                <div class="step-desc" v-if="submission.layout_result">
                  تم مطابقة إحداثيات القالب v{{ submission.layout_result.data?.exam_version || '1.0' }} وتحديد مناطق الدوائر
                </div>
              </div>
            </div>

            <!-- OMR + AI Verification Step -->
            <div class="step" :class="getStepClass('omr_result')">
              <div class="step-icon">3</div>
              <div class="step-content">
                <div class="step-title">قراءة التظليل والتحقق الذكي (OMR + AI Verification)</div>
                <div class="step-desc" v-if="submission.omr_result">
                  تحليل شدة التظليل بالـ OpenCV + معالجة الالتباس بشبكة الـ CNN المحلية
                </div>
              </div>
            </div>

            <!-- Grading / Verification -->
            <div class="step" :class="getStepClass('verification_result')">
              <div class="step-icon">4</div>
              <div class="step-content">
                <div class="step-title">فحص التناسق الأكاديمي والتدقيق (Consistency & Auditing)</div>
                <div class="step-desc" v-if="submission.verification_result">
                  التحقق من عدم تكرار الورقة ومطابقة الباركود مع سجلات التدقيق
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- AI Verification Log Card -->
        <div class="card ai-card" v-if="hasAILog">
          <div class="section-header">
            <h3>سجل التحقق بالذكاء الاصطناعي (AI CNN Log)</h3>
            <span class="badge badge-success">مفعّل</span>
          </div>
          <div class="ai-log-list">
            <div 
              v-for="log in aiVerificationLogs" 
              :key="'ai-log-' + log.question_id"
              class="ai-log-item"
            >
              <div class="log-info">
                <strong>سؤال {{ log.question_id }}</strong>: كان هناك التباس في التظليل الكلاسيكي
              </div>
              <div class="log-resolution">
                <span class="badge badge-warning">قبل الذكاء الاصطناعي: ملتبس</span>
                <span class="arrow">←</span>
                <span class="badge badge-success">قرار الـ CNN: {{ log.resolution }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Detailed Questions Grid -->
        <div class="card results-card">
          <div class="section-header">
            <h3>نتائج الأسئلة التفصيلية</h3>
          </div>
          
          <div class="questions-grid">
            <div 
              v-for="q in mcqQuestions" 
              :key="'detail-q-' + q.question_id"
              class="q-result-row"
              :class="{ 'highlighted-row': hoveredQ === q.question_id }"
            >
              <div class="q-header">
                <span class="q-num">سؤال {{ q.question_id }}</span>
                <span class="badge" :class="q.is_correct ? 'badge-success' : 'badge-danger'">
                  {{ q.is_correct ? 'إجابة صحيحة' : 'إجابة خاطئة' }}
                </span>
                <span class="badge badge-warning" v-if="q.bubble_state === 'ambiguous'">تدخل الذكاء الاصطناعي</span>
              </div>

              <div class="q-bubbles-row">
                <div 
                  v-for="choice in getChoicesForQuestion(q.question_id)" 
                  :key="'btn-' + choice.bubble_id"
                  class="q-bubble-btn"
                  :class="getBubbleBtnClass(q, choice.choice)"
                >
                  {{ choice.choice }}
                </div>
              </div>

              <div class="q-footer">
                <span>الإجابة المختارة: <strong>{{ q.marked_choice || 'بدون إجابة' }}</strong></span>
                <span>الإجابة النموذجية: <strong>{{ q.correct_choice }}</strong></span>
                <span>الثقة: <strong>{{ (q.final_confidence * 100).toFixed(0) }}%</strong></span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <p v-else class="text-center text-muted" style="padding: 100px;">جاري تحميل تفاصيل التصحيح...</p>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { submissionsAPI } from '../api/endpoints.js'

const route = useRoute()
const submission = ref(null)
const hoveredQ = ref(null)

const paperWidth = ref(210.0)
const paperHeight = ref(297.0)

const getMediaUrl = (path) => {
  if (!path) return ''
  if (path.startsWith('http')) return path
  return `http://localhost:8000${path}`
}

const mcqQuestions = computed(() => {
  return submission.value?.omr_result?.data?.questions || []
})

const showOverlays = ref(true)

const getChoicesForQuestion = (qId) => {
  const layoutQuestions = submission.value?.layout_result?.data?.detected_regions?.mcq_questions || []
  const templateQuestions = submission.value?.exam_template?.template_data?.mcq_questions || 
                            submission.value?.exam?.template?.template_data?.mcq_questions || []
  
  const found = layoutQuestions.find(q => String(q.question_id) === String(qId)) ||
                templateQuestions.find(q => String(q.question_id) === String(qId))
                
  if (found && found.choices) return found.choices
  return []
}

const getOverlayStyle = (reg) => {
  if (!reg) return {}
  const w = reg.width_mm || 4.5
  const h = reg.height_mm || 4.5
  const cx = reg.dx_mm + w / 2.0
  const cy = reg.dy_mm + h / 2.0
  return {
    left: `${(cx / paperWidth.value) * 100}%`,
    top: `${(cy / paperHeight.value) * 100}%`,
    width: `${(w / paperWidth.value) * 100}%`,
    height: `${(h / paperHeight.value) * 100}%`
  }
}

const getOverlayClass = (q, letter) => {
  if (q.marked_choice === letter) {
    return q.is_correct ? 'overlay-selected-correct' : 'overlay-selected-incorrect'
  }
  if (q.correct_choice === letter) {
    return 'overlay-correct-key'
  }
  return 'overlay-normal'
}

const getBubbleBtnClass = (q, letter) => {
  if (q.marked_choice === letter) {
    return q.is_correct ? 'bubble-btn-correct' : 'bubble-btn-incorrect'
  }
  if (q.correct_choice === letter) {
    return 'bubble-btn-key'
  }
  return ''
}

const getStepClass = (key) => {
  if (!submission.value) return ''
  if (submission.value[key]) return 'step-completed'
  if (submission.value.status === 'failed') return 'step-failed'
  return ''
}

const hasAILog = computed(() => {
  return mcqQuestions.value.some(q => q.bubble_state === 'ambiguous')
})

const aiVerificationLogs = computed(() => {
  return mcqQuestions.value
    .filter(q => q.bubble_state === 'ambiguous')
    .map(q => ({
      question_id: q.question_id,
      resolution: q.marked_choice ? `الفقاعة [${q.marked_choice}] ممتلئة` : 'الفقاعة ممسوحة/فارغة'
    }))
})

function statusBadge(s) {
  return { completed: 'badge badge-success', needs_review: 'badge badge-warning', failed: 'badge badge-danger' }[s] || 'badge badge-info'
}
function statusLabel(s) {
  return { completed: 'مكتمل', needs_review: 'مراجعة', failed: 'فشل', pending: 'انتظار', processing: 'معالجة' }[s] || s
}

onMounted(async () => {
  try {
    const { data } = await submissionsAPI.get(route.params.id)
    submission.value = data
  } catch (err) {
    console.error('Load error:', err)
  }
})
</script>

<style scoped>
.detail-container {
  display: flex;
  flex-direction: column;
  gap: 24px;
  text-align: right;
  direction: rtl;
  padding: 30px;
  background-color: var(--color-bg-primary);
  min-height: 100vh;
}

.topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--color-border);
  padding-bottom: 15px;
}

.page-title {
  font-size: 30px;
  font-weight: 800;
  margin: 0 0 5px;
  color: var(--color-text-primary);
}

.page-subtitle {
  color: var(--color-text-secondary);
  font-size: 14px;
  margin: 0;
}

.content-grid {
  display: grid;
  grid-template-columns: 1fr 1.2fr;
  gap: 25px;
  align-items: start;
}

@media (max-width: 1200px) {
  .content-grid {
    grid-template-columns: 1fr;
  }
}

.card {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: 16px;
  box-shadow: var(--shadow-sm);
  padding: 24px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--color-border);
  padding-bottom: 12px;
  margin-bottom: 20px;
}

.section-header h3 {
  font-size: 18px;
  font-weight: 700;
  margin: 0;
  color: var(--color-text-primary);
}

/* Visualizer Wrapper & Overlays */
.visualizer-wrapper {
  background: var(--color-bg-primary);
  padding: 15px;
  border-radius: 12px;
  display: flex;
  justify-content: center;
  align-items: center;
}

.image-relative-container {
  position: relative;
  width: 100%;
  max-width: 500px;
  box-shadow: var(--shadow-md);
  border-radius: 8px;
  overflow: hidden;
}

.sheet-img {
  width: 100%;
  height: auto;
  display: block;
}

.image-bubble-overlay {
  position: absolute;
  border-radius: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  cursor: help;
  transition: transform 0.1s;
}

.image-bubble-overlay:hover {
  transform: translate(-50%, -50%) scale(1.3);
  z-index: 100;
}

.overlay-letter {
  font-size: 7px;
  color: #fff;
  text-shadow: 0 1px 2px rgba(0,0,0,0.8);
}

/* Colors for overlays based on OMR result */
.overlay-selected-correct {
  border: 2px solid var(--color-success);
  background-color: rgba(16, 185, 129, 0.3);
}
.overlay-selected-incorrect {
  border: 2px solid var(--color-danger);
  background-color: rgba(239, 68, 68, 0.3);
}
.overlay-correct-key {
  border: 2px dashed var(--color-success);
  background-color: rgba(16, 185, 129, 0.1);
}
.overlay-normal {
  border: 1px solid rgba(0, 0, 0, 0.3);
  background-color: rgba(255, 255, 255, 0.15);
}

/* Stepper styling */
.pipeline-stepper {
  display: flex;
  flex-direction: column;
  gap: 20px;
  position: relative;
  padding-right: 15px;
}
.pipeline-stepper::before {
  content: '';
  position: absolute;
  top: 15px;
  bottom: 15px;
  right: 28px;
  width: 2px;
  background: var(--color-border);
  z-index: 0;
}

.step {
  display: flex;
  gap: 20px;
  position: relative;
  z-index: 1;
}

.step-icon {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--color-bg-primary);
  border: 2px solid var(--color-border);
  color: var(--color-text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 13px;
}

.step-content {
  flex: 1;
}

.step-title {
  font-weight: 600;
  color: var(--color-text-primary);
  font-size: 15px;
}

.step-desc {
  font-size: 13px;
  color: var(--color-text-secondary);
  margin-top: 4px;
}

.step-completed .step-icon {
  background: var(--color-accent-glow);
  border-color: var(--color-accent);
  color: var(--color-accent);
}
.step-completed .step-title {
  color: var(--color-accent);
}

/* Stats */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: 16px;
  padding: 20px;
  text-align: center;
  border-top: 4px solid var(--accent-color);
  box-shadow: var(--shadow-sm);
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.stat-label {
  font-size: 13px;
  color: var(--color-text-secondary);
  margin-top: 4px;
}

/* AI verification log items */
.ai-log-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.ai-log-item {
  background: var(--color-accent-glow);
  border: 1px solid var(--color-accent-glow);
  border-radius: 10px;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.log-info {
  font-size: 14px;
  color: var(--color-text-primary);
}

.log-resolution {
  display: flex;
  align-items: center;
  gap: 10px;
}

.arrow {
  color: var(--color-accent);
  font-weight: 700;
}

/* Questions Grid */
.questions-grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.q-result-row {
  border: 1px solid var(--color-border);
  border-radius: 12px;
  padding: 16px;
  background: var(--color-bg-card);
  transition: all 0.2s;
}

.q-result-row:hover, .highlighted-row {
  border-color: var(--color-accent);
  box-shadow: var(--shadow-sm);
  background: var(--color-bg-hover);
}

.q-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.q-num {
  font-weight: 700;
  color: var(--color-text-primary);
}

.q-bubbles-row {
  display: flex;
  gap: 10px;
  margin-bottom: 12px;
}

.q-bubble-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: 1px solid var(--color-border);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 14px;
  color: var(--color-text-secondary);
  background: var(--color-bg-primary);
}

/* bubble button variants */
.bubble-btn-correct {
  background-color: var(--color-success) !important;
  border-color: var(--color-success) !important;
  color: #fff !important;
}
.bubble-btn-incorrect {
  background-color: var(--color-danger) !important;
  border-color: var(--color-danger) !important;
  color: #fff !important;
}
.bubble-btn-key {
  border: 2px dashed var(--color-success) !important;
  color: var(--color-success) !important;
}

.q-footer {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: var(--color-text-secondary);
  border-top: 1px dashed var(--color-border);
  padding-top: 8px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  font-size: 14px;
}
.info-row .label {
  color: var(--color-text-secondary);
}
.info-row .value {
  color: var(--color-text-primary);
}
.mt-sm { margin-top: 8px; }
.code-val {
  font-family: var(--font-mono);
  background: var(--color-bg-primary);
  padding: 2px 6px;
  border-radius: 4px;
}

.badge {
  display: inline-block;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
}
.badge-success { background: var(--color-success-bg); color: var(--color-success); }
.badge-warning { background: var(--color-warning-bg); color: var(--color-warning); }
.badge-danger { background: var(--color-danger-bg); color: var(--color-danger); }
.badge-info { background: var(--color-info-bg); color: var(--color-info); }

.btn {
  padding: 10px 20px;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  border: none;
  font-size: 14px;
  text-decoration: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.btn-secondary {
  background-color: var(--color-bg-primary);
  color: var(--color-text-primary);
  border: 1px solid var(--color-border);
}
.btn-secondary:hover {
  background-color: var(--color-bg-hover);
}
</style>
