<template>
  <div class="submissions-container">
    <div class="topbar">
      <div>
        <h1 class="page-title">أوراق الطلاب المصححة</h1>
        <p class="page-subtitle">رفع وإدارة ومتابعة تصحيح الأوراق عبر النظام الهجين</p>
      </div>
      <button class="btn btn-primary" @click="openUploadModal">+ رفع حزمة أوراق جديدة</button>
    </div>

    <!-- Stats Bar Dashboard -->
    <div class="stats-grid">
      <div class="stat-card" style="--accent-color: #3b82f6;">
        <div class="stat-value">{{ stats.total }}</div>
        <div class="stat-label">إجمالي الأوراق</div>
      </div>
      <div class="stat-card" style="--accent-color: #10b981;">
        <div class="stat-value">{{ stats.completed }}</div>
        <div class="stat-label">أوراق مصححة بالكامل</div>
      </div>
      <div class="stat-card" style="--accent-color: #f59e0b;">
        <div class="stat-value">{{ stats.needsReview }}</div>
        <div class="stat-label">تحت المراجعة البشرية</div>
      </div>
      <div class="stat-card" style="--accent-color: #ef4444;">
        <div class="stat-value">{{ stats.failed }}</div>
        <div class="stat-label">أوراق فشل تصحيحها</div>
      </div>
    </div>

    <!-- Filters Pane -->
    <div class="card filters-card">
      <div class="filters-layout">
        <div class="form-group search-group">
          <input 
            type="text" 
            v-model="filters.search" 
            placeholder="البحث باسم الطالب أو رقم الهوية..."
            @input="debouncedFetch"
          />
        </div>
        
        <div class="form-group">
          <select v-model="filters.exam" @change="fetchSubmissions">
            <option value="">جميع الاختبارات</option>
            <option v-for="exam in exams" :key="exam.id" :value="exam.id">
              {{ exam.name }}
            </option>
          </select>
        </div>

        <div class="form-group">
          <select v-model="filters.status" @change="fetchSubmissions">
            <option value="">جميع الحالات</option>
            <option value="completed">مكتمل</option>
            <option value="needs_review">تحت المراجعة</option>
            <option value="failed">فشل</option>
            <option value="pending">انتظار</option>
          </select>
        </div>
      </div>
    </div>

    <!-- Data Table Card -->
    <div class="card table-card">
      <table class="data-table" v-if="submissions.length">
        <thead>
          <tr>
            <th>اسم الطالب</th>
            <th>الاختبار</th>
            <th>الدرجة النهائية</th>
            <th>حالة التدقيق</th>
            <th>نسبة ثقة OMR</th>
            <th>زمن المعالجة</th>
            <th>تاريخ الرفع</th>
            <th>الإجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="sub in submissions" :key="sub.id" class="submission-row">
            <td class="font-medium" @click="goToDetail(sub.id)">
              {{ sub.student_name || 'غير محدد (البحث مستمر)' }}
            </td>
            <td @click="goToDetail(sub.id)">{{ sub.exam_name }}</td>
            <td class="font-bold score-cell" @click="goToDetail(sub.id)">
              {{ sub.total_score != null ? sub.total_score : '—' }}
            </td>
            <td @click="goToDetail(sub.id)">
              <span :class="statusBadge(sub.status)">{{ statusLabel(sub.status) }}</span>
            </td>
            <td @click="goToDetail(sub.id)">
              <div v-if="sub.overall_confidence != null" class="confidence-wrapper">
                <div class="mini-progress-bar">
                  <div 
                    class="mini-progress-fill" 
                    :class="confClass(sub.overall_confidence)" 
                    :style="{ width: (sub.overall_confidence * 100) + '%' }"
                  ></div>
                </div>
                <span class="conf-percent">{{ (sub.overall_confidence * 100).toFixed(0) }}%</span>
              </div>
              <span v-else class="text-muted">—</span>
            </td>
            <td @click="goToDetail(sub.id)">
              {{ sub.processing_time_ms ? (sub.processing_time_ms / 1000).toFixed(2) + 's' : '—' }}
            </td>
            <td @click="goToDetail(sub.id)">
              {{ new Date(sub.created_at).toLocaleDateString('ar') }}
            </td>
            <td>
              <div class="actions-cell">
                <button class="btn-action btn-action-secondary" @click.stop="goToDetail(sub.id)" title="عرض التفاصيل">
                  <svg class="btn-action-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width: 14px; height: 14px;">
                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>
                  </svg>
                </button>
                <button 
                  class="btn-action btn-action-primary" 
                  @click.stop="reprocessPaper(sub.id)" 
                  :disabled="reprocessingId === sub.id"
                  title="إعادة تصحيح الورقة"
                >
                  <svg v-if="reprocessingId !== sub.id" class="btn-action-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width: 14px; height: 14px;">
                    <polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>
                  </svg>
                  <span v-else>...</span>
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
      <div v-else class="text-center text-muted empty-state">
        <p>لا توجد أوراق مطابقة للبحث أو معالجة حالياً</p>
      </div>
    </div>

    <!-- Upload Sheets Modal -->
    <div class="modal-backdrop" v-if="isUploadOpen">
      <div class="modal">
        <div class="modal-header">
          <h2>رفع حزمة أوراق إجابة جديدة</h2>
          <button class="btn-close" @click="closeUploadModal">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width: 20px; height: 20px;">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>
        
        <div class="modal-body">
          <div class="form-group">
            <label>حدد الاختبار</label>
            <select v-model="uploadForm.exam">
              <option value="" disabled>اختر الاختبار المخصص للقوالب...</option>
              <option v-for="exam in exams" :key="exam.id" :value="exam.id">
                {{ exam.name }}
              </option>
            </select>
          </div>

          <div class="form-group">
            <label>اسم الدفعة / الحزمة</label>
            <input type="text" v-model="uploadForm.batch_name" placeholder="مثال: دفعة نموذج أ - صالة 1" />
          </div>

          <div class="form-group">
            <label>ملفات الأوراق (صور PNG / JPG)</label>
            <div 
              class="drag-drop-zone"
              @dragover.prevent
              @drop.prevent="onFileDrop"
              @click="$refs.fileInput.click()"
            >
              <div class="upload-icon-container">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width: 40px; height: 40px; stroke: var(--color-text-secondary);">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>
                </svg>
              </div>
              <p v-if="!uploadFiles.length">اسحب وأسقط صور أوراق الإجابة هنا، أو اضغط للتصفح</p>
              <p v-else class="font-bold text-accent">تم اختيار {{ uploadFiles.length }} ملف إجابة</p>
              <span class="file-info-sub">صيغ الصور المدعومة: JPEG, PNG</span>
            </div>
            <input 
              type="file" 
              ref="fileInput" 
              multiple 
              accept="image/*" 
              style="display: none;" 
              @change="onFileSelect"
            />
          </div>

          <div v-if="uploadError" class="alert alert-danger">
            {{ uploadError }}
          </div>
          <div v-if="uploadSuccess" class="alert alert-success">
            {{ uploadSuccess }}
          </div>
        </div>

        <div class="modal-footer">
          <button class="btn btn-secondary" @click="closeUploadModal" :disabled="uploading">إلغاء</button>
          <button class="btn btn-primary" @click="submitUpload" :disabled="uploading">
            {{ uploading ? 'جاري رفع ومعالجة الدفعة...' : 'بدء المعالجة والتصحيح' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { submissionsAPI, examsAPI } from '../api/endpoints.js'

const router = useRouter()
const submissions = ref([])
const exams = ref([])

const filters = ref({
  search: '',
  exam: '',
  status: ''
})

const stats = computed(() => {
  const total = submissions.value.length
  const completed = submissions.value.filter(s => s.status === 'completed').length
  const needsReview = submissions.value.filter(s => s.status === 'needs_review').length
  const failed = submissions.value.filter(s => s.status === 'failed').length
  return { total, completed, needsReview, failed }
})

const isUploadOpen = ref(false)
const uploading = ref(false)
const uploadError = ref('')
const uploadSuccess = ref('')
const uploadFiles = ref([])
const uploadForm = ref({
  exam: '',
  batch_name: ''
})

const reprocessingId = ref(null)
const fileInput = ref(null)

let debounceTimer = null
const debouncedFetch = () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => {
    fetchSubmissions()
  }, 300)
}

const fetchSubmissions = async () => {
  try {
    const params = {
      ordering: '-created_at'
    }
    if (filters.value.search) params.search = filters.value.search
    if (filters.value.exam) params.exam = filters.value.exam
    if (filters.value.status) params.status = filters.value.status

    const { data } = await submissionsAPI.list(params)
    submissions.value = data.results || []
  } catch (err) {
    console.error('Failed to load submissions:', err)
  }
}

const fetchExams = async () => {
  try {
    const { data } = await examsAPI.list()
    exams.value = data.results || []
  } catch (err) {
    console.error('Failed to load exams:', err)
  }
}

onMounted(() => {
  fetchSubmissions()
  fetchExams()
})

const goToDetail = (id) => {
  router.push(`/submissions/${id}`)
}

const reprocessPaper = async (id) => {
  reprocessingId.value = id
  try {
    await submissionsAPI.process(id)
    alert('تم وضع الورقة في قائمة الانتظار لإعادة المعالجة والتصحيح.')
    fetchSubmissions()
  } catch (err) {
    console.error('Failed to reprocess:', err)
    alert('فشل تشغيل محرك التصحيح للورقة.')
  } finally {
    reprocessingId.value = null
  }
}

// Upload Modal Logic
const openUploadModal = () => {
  uploadForm.value = { exam: '', batch_name: '' }
  uploadFiles.value = []
  uploadError.value = ''
  uploadSuccess.value = ''
  isUploadOpen.value = true
}

const closeUploadModal = () => {
  isUploadOpen.value = false
}

const onFileSelect = (e) => {
  uploadFiles.value = Array.from(e.target.files)
}

const onFileDrop = (e) => {
  if (e.dataTransfer.files) {
    uploadFiles.value = Array.from(e.dataTransfer.files)
  }
}

const submitUpload = async () => {
  if (!uploadForm.value.exam) {
    uploadError.value = 'الرجاء اختيار اختبار لتخصيص القالب.'
    return
  }
  if (!uploadFiles.value.length) {
    uploadError.value = 'الرجاء تحديد صورة ورقة إجابة واحدة على الأقل.'
    return
  }

  uploading.value = true
  uploadError.value = ''
  uploadSuccess.value = ''

  try {
    const formData = new FormData()
    formData.append('exam', uploadForm.value.exam)
    formData.append('batch_name', uploadForm.value.batch_name || 'دفعة رفع يدوي')
    
    uploadFiles.value.forEach(file => {
      formData.append('papers', file)
    })

    const { data } = await submissionsAPI.bulkUpload(formData)
    uploadSuccess.value = `تم رفع الدفعة بنجاح! معرّف الحزمة: ${data.batch_id}. جاري بدء المعالجة.`
    
    setTimeout(() => {
      closeUploadModal()
      fetchSubmissions()
    }, 2000)
  } catch (err) {
    console.error('Upload failed:', err)
    uploadError.value = err.response?.data?.error || 'فشلت عملية الرفع للدفعة.'
  } finally {
    uploading.value = false
  }
}

// Status & CSS Helpers
function statusBadge(s) {
  return { completed: 'badge badge-success', needs_review: 'badge badge-warning', failed: 'badge badge-danger' }[s] || 'badge badge-info'
}
function statusLabel(s) {
  return { completed: 'مكتمل', needs_review: 'مراجعة', failed: 'فشل', pending: 'انتظار', processing: 'معالجة' }[s] || s
}
function confClass(c) {
  return c >= 0.8 ? 'high' : c >= 0.5 ? 'medium' : 'low'
}
</script>

<style scoped>
.submissions-container {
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

/* Stats Dashboard Bar */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}

@media (max-width: 1024px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.stat-card {
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: 16px;
  padding: 24px;
  text-align: center;
  border-top: 5px solid var(--accent-color);
  box-shadow: var(--shadow-sm);
  transition: transform 0.2s;
}
.stat-card:hover {
  transform: translateY(-2px);
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
  color: var(--color-text-primary);
}

.stat-label {
  font-size: 14px;
  color: var(--color-text-secondary);
  margin-top: 6px;
}

/* Filters Layout */
.filters-card {
  padding: 16px 24px;
}

.filters-layout {
  display: flex;
  gap: 20px;
  align-items: center;
}

.search-group {
  flex: 1;
}

.filters-layout input, .filters-layout select {
  width: 100%;
  padding: 12px 16px;
  border: 1px solid var(--color-border);
  border-radius: 10px;
  background: var(--color-bg-primary);
  color: var(--color-text-primary);
  font-size: 14px;
  outline: none;
  box-sizing: border-box;
}

.filters-layout input:focus, .filters-layout select:focus {
  border-color: var(--color-accent);
}

/* Table styling */
.table-card {
  padding: 0;
  overflow: hidden;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
}

.data-table th, .data-table td {
  padding: 18px 24px;
  border-bottom: 1px solid var(--color-border);
}

.data-table th {
  background-color: var(--color-bg-hover);
  color: var(--color-text-secondary);
  font-weight: 600;
  font-size: 14px;
  text-transform: uppercase;
}

.submission-row {
  cursor: pointer;
  transition: background-color 0.2s;
}

.submission-row:hover {
  background-color: var(--color-bg-hover);
}

.font-medium {
  font-weight: 500;
  color: var(--color-text-primary);
}
.font-bold {
  font-weight: 700;
}

.score-cell {
  color: var(--color-accent);
  font-size: 16px;
}

/* Confidence indicators */
.confidence-wrapper {
  display: flex;
  align-items: center;
  gap: 12px;
}

.mini-progress-bar {
  width: 70px;
  height: 6px;
  background-color: var(--color-border);
  border-radius: 3px;
  overflow: hidden;
}

.mini-progress-fill {
  height: 100%;
  border-radius: 3px;
}

.mini-progress-fill.high { background-color: var(--color-success); }
.mini-progress-fill.medium { background-color: var(--color-warning); }
.mini-progress-fill.low { background-color: var(--color-danger); }

.conf-percent {
  font-size: 13px;
  font-weight: 500;
}

.actions-cell {
  display: flex;
  gap: 8px;
}

.btn-action {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  border: 1px solid var(--color-border);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 13px;
  transition: background-color 0.2s;
  background: var(--color-bg-card);
  color: var(--color-text-primary);
}
.btn-action:hover {
  background-color: var(--color-bg-hover);
}

.empty-state {
  padding: 80px 20px;
}

/* Modal styling */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(8, 6, 13, 0.6);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: var(--color-bg-secondary);
  border: 1px solid var(--color-border);
  border-radius: 20px;
  box-shadow: var(--shadow-lg);
  width: 550px;
  max-width: 90%;
  display: flex;
  flex-direction: column;
  text-align: right;
  overflow: hidden;
  animation: slideUp 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px;
  border-bottom: 1px solid var(--color-border);
}

.modal-header h2 {
  font-size: 22px;
  font-weight: 700;
  margin: 0;
  color: var(--color-text-primary);
}

.btn-close {
  background: none;
  border: none;
  font-size: 28px;
  cursor: pointer;
  color: var(--color-text-muted);
  line-height: 1;
}

.modal-body {
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 20px;
  overflow-y: auto;
  max-height: 60vh;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-group label {
  font-size: 14px;
  font-weight: 600;
  color: var(--color-text-primary);
}

.form-group input, .form-group select {
  padding: 12px 16px;
  border: 1px solid var(--color-border);
  border-radius: 10px;
  background: var(--color-bg-primary);
  color: var(--color-text-primary);
  font-size: 15px;
  outline: none;
  transition: border-color var(--transition-fast);
}

.form-group input:focus, .form-group select:focus {
  border-color: var(--color-accent);
}

/* Drag-Drop Zone */
.drag-drop-zone {
  border: 2px dashed var(--color-border);
  border-radius: 12px;
  padding: 30px;
  text-align: center;
  cursor: pointer;
  background-color: var(--color-bg-primary);
  transition: border-color 0.2s, background-color 0.2s;
  color: var(--color-text-primary);
}
.drag-drop-zone:hover {
  border-color: var(--color-accent);
  background-color: var(--color-accent-glow);
}

.upload-icon {
  font-size: 36px;
  margin-bottom: 12px;
}

.file-info-sub {
  display: block;
  font-size: 12px;
  color: var(--color-text-muted);
  margin-top: 6px;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 20px 24px;
  border-top: 1px solid var(--color-border);
  background: var(--color-bg-primary);
}

.alert {
  padding: 12px 16px;
  border-radius: 8px;
  font-size: 14px;
}

.alert-danger {
  background-color: var(--color-danger-bg);
  color: var(--color-danger);
  border: 1px solid rgba(239, 68, 68, 0.2);
}
.alert-success {
  background-color: var(--color-success-bg);
  color: var(--color-success);
  border: 1px solid rgba(16, 185, 129, 0.2);
}

/* Base Buttons */
.btn {
  padding: 12px 24px;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: all 0.2s;
}

.btn-primary {
  background: var(--color-accent);
  color: #fff;
  box-shadow: var(--shadow-glow);
}
.btn-primary:hover {
  background: var(--color-accent-hover);
  transform: translateY(-1px);
}

.btn-secondary {
  background-color: var(--color-bg-primary);
  color: var(--color-text-primary);
  border: 1px solid var(--color-border);
}
.btn-secondary:hover {
  background-color: var(--color-bg-hover);
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none !important;
}

.badge {
  display: inline-block;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
}
.badge-success { background: var(--color-success-bg); color: var(--color-success); }
.badge-warning { background: var(--color-warning-bg); color: var(--color-warning); }
.badge-danger { background: var(--color-danger-bg); color: var(--color-danger); }
.badge-info { background: var(--color-info-bg); color: var(--color-info); }

@keyframes slideUp {
  from { transform: translateY(20px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}
</style>
