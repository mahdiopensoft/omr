<template>
  <div class="dashboard-wrapper" style="display: flex; flex-direction: column; gap: var(--space-xl);">
    <div style="display: flex; justify-content: space-between; align-items: center;">
      <div>
        <h1 style="font-size: 1.875rem; font-weight: 800; margin-bottom: var(--space-xs);">الاستخراج الشامل الحقيقي</h1>
        <p style="color: var(--color-text-secondary); font-weight: 600;">واجهة التكامل المباشر مع محرك الباك-إند (Live API Integration)</p>
      </div>
      <button v-if="submission && submission.status === 'completed'" @click="reset" class="btn btn-primary flex items-center gap-sm">
        معالجة وثيقة جديدة
      </button>
    </div>

    <!-- Error State (e.g. No Exams) -->
    <div v-if="errorMsg" class="card" style="border-left: 4px solid var(--color-danger-bg); color: var(--color-danger-bg); background: rgba(239, 68, 68, 0.05);">
      <h3 style="font-weight: 800; margin-bottom: var(--space-xs);">خطأ في النظام</h3>
      <p>{{ errorMsg }}</p>
    </div>

    <!-- Upload Section -->
    <div v-if="!submission && exams.length > 0 && !isUploading" class="card" style="display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 4rem 2rem; border: 2px dashed var(--color-border); cursor: pointer;" @click="triggerFileInput" @dragover.prevent @drop.prevent="handleDrop">
      <input type="file" ref="fileInput" accept="image/*,application/pdf" style="display: none" @change="handleFileSelect" />
      <div style="width: 64px; height: 64px; border-radius: var(--radius-md); background: var(--color-bg-secondary); display: flex; align-items: center; justify-content: center; margin-bottom: var(--space-lg);">
        <UploadCloud style="width: 32px; height: 32px; color: var(--color-text-secondary);" />
      </div>
      <h2 style="font-size: 1.25rem; font-weight: 800; margin-bottom: var(--space-sm);">ارفع الوثيقة الفعلية للمحرك</h2>
      <p style="color: var(--color-text-secondary); font-weight: 600; text-align: center; margin-bottom: var(--space-md);">سيتم ربطها بالاختبار: {{ selectedExam?.name || exams[0]?.name }}</p>
      
      <div v-if="exams.length > 1" style="display: flex; align-items: center; gap: var(--space-sm); margin-top: var(--space-md);" @click.stop>
        <span style="font-size: 0.875rem; color: var(--color-text-secondary);">اختر الاختبار:</span>
        <select v-model="selectedExamId" class="form-input" style="width: 200px; padding: 4px 8px;">
          <option v-for="exam in exams" :key="exam.id" :value="exam.id">{{ exam.name }}</option>
        </select>
      </div>
    </div>

    <!-- Uploading / Starting Status -->
    <div v-if="isUploading" class="card" style="display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 3rem;">
      <Loader2 class="spin" style="width: 48px; height: 48px; color: var(--color-accent); margin-bottom: var(--space-md);" />
      <h3 style="font-weight: 800;">جاري رفع الوثيقة وتهيئة المحرك...</h3>
    </div>

    <!-- Processing Monitor (Real API Data) -->
    <div v-if="submission" style="display: flex; flex-direction: column; gap: var(--space-lg);">
      <div class="card">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-lg); border-bottom: 1px solid var(--color-border); padding-bottom: var(--space-md);">
          <div>
            <h3 style="font-size: 1.25rem; font-weight: 800;">مراقبة المحرك المباشرة (Engine Monitor)</h3>
            <div style="font-size: 0.875rem; color: var(--color-text-secondary); margin-top: 4px;">ID: {{ submission.id }}</div>
          </div>
          <span :class="['badge', 'badge-' + statusSeverity(submission.status)]" style="font-size: 1rem; padding: var(--space-xs) var(--space-md);">
            {{ statusLabel(submission.status) }}
          </span>
        </div>

        <!-- Real-time Current Engine -->
        <div style="display: flex; align-items: center; gap: var(--space-md); margin-bottom: var(--space-lg); padding: var(--space-md); background: var(--color-bg-secondary); border-radius: var(--radius-sm);">
          <ServerCog style="width: 24px; height: 24px; color: var(--color-accent);" :class="{ spin: submission.status === 'processing' }" />
          <div>
            <div style="font-weight: 700; color: var(--color-text-secondary); font-size: 0.75rem; text-transform: uppercase;">المحرك النشط حالياً</div>
            <div style="font-weight: 800; font-size: 1.1rem;">
              {{ submission.current_engine || (submission.status === 'pending' ? 'في انتظار البدء (Pending)' : 'اكتملت المعالجة') }}
            </div>
          </div>
        </div>

        <div v-if="submission.error_message" style="color: #ef4444; background: rgba(239, 68, 68, 0.1); padding: var(--space-md); border-radius: var(--radius-sm); font-weight: 700; margin-bottom: var(--space-md);">
          رسالة الخطأ: {{ submission.error_message }}
        </div>
      </div>

      <!-- Real Results Display (Two Columns) -->
      <div v-if="submission.status === 'completed' || submission.status === 'needs_review' || submission.status === 'failed'" style="display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-lg);">
        
        <!-- Extracted Images / Alignment -->
        <div class="card" style="display: flex; flex-direction: column;">
          <h3 style="font-size: 1.1rem; font-weight: 800; margin-bottom: var(--space-md); border-bottom: 1px solid var(--color-border); padding-bottom: var(--space-sm);">الوثيقة بعد الوزن (Aligned)</h3>
          <div style="flex: 1; background: var(--color-bg-secondary); border-radius: var(--radius-sm); border: 1px solid var(--color-border); min-height: 400px; display: flex; align-items: center; justify-content: center; overflow: hidden;">
            <img v-if="submission.aligned_image" :src="submission.aligned_image" style="max-width: 100%; max-height: 600px; object-fit: contain;" />
            <img v-else-if="submission.original_image" :src="submission.original_image" style="max-width: 100%; max-height: 600px; object-fit: contain; opacity: 0.8;" />
            <div v-else style="color: var(--color-text-secondary); font-weight: 600;">لا توجد صورة متوفرة</div>
          </div>
        </div>

        <!-- Raw Backend JSON / Engine Results -->
        <div class="card" style="display: flex; flex-direction: column;">
          <h3 style="font-size: 1.1rem; font-weight: 800; margin-bottom: var(--space-md); border-bottom: 1px solid var(--color-border); padding-bottom: var(--space-sm);">البيانات المستخرجة (Real Backend Results)</h3>
          <div style="flex: 1; background: #1e1e1e; border-radius: var(--radius-sm); border: 1px solid var(--color-border); padding: var(--space-md); overflow-y: auto; max-height: 600px;">
            <pre style="margin: 0; font-family: monospace; font-size: 0.85rem; color: #d4d4d4; text-align: left; white-space: pre-wrap;" dir="ltr">{{ formatResults() }}</pre>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { UploadCloud, Loader2, ServerCog } from 'lucide-vue-next'
import { examsAPI, submissionsAPI } from '../api/endpoints.js'
import api from '../api/client.js'

const exams = ref([])
const selectedExamId = ref(null)
const errorMsg = ref('')

const isUploading = ref(false)
const submission = ref(null)
const fileInput = ref(null)
let pollInterval = null

const selectedExam = computed(() => exams.value.find(e => e.id === selectedExamId.value))

onMounted(async () => {
  try {
    const res = await examsAPI.list()
    exams.value = res.data.results || []
    if (exams.value.length > 0) {
      selectedExamId.value = exams.value[0].id
    } else {
      errorMsg.value = 'لا توجد أي اختبارات (Exams) في النظام لربط الوثيقة بها. يرجى إنشاء اختبار أولاً.'
    }
  } catch (err) {
    console.error('Failed to load exams', err)
    errorMsg.value = 'فشل الاتصال بالباك-إند. تأكد من أن السيرفر يعمل على بورت 8000.'
  }
})

onUnmounted(() => {
  stopPolling()
})

function triggerFileInput() {
  if (fileInput.value) fileInput.value.click()
}

function handleFileSelect(e) {
  const file = e.target.files[0]
  if (file) uploadAndProcess(file)
}

function handleDrop(e) {
  const file = e.dataTransfer.files[0]
  if (file) uploadAndProcess(file)
}

async function uploadAndProcess(file) {
  if (!selectedExamId.value) return
  isUploading.value = true
  errorMsg.value = ''
  submission.value = null
  
  try {
    // 1. Bulk Upload creates a batch and pending submissions
    const formData = new FormData()
    formData.append('exam', selectedExamId.value)
    formData.append('batch_name', 'Full Extraction Test ' + new Date().toLocaleTimeString())
    formData.append('papers', file)

    const uploadRes = await submissionsAPI.bulkUpload(formData)
    
    // Fetch the submissions for this batch to get the submission ID
    const batchId = uploadRes.data.batch_id
    const subsRes = await submissionsAPI.list({ batch: batchId })
    
    if (subsRes.data.results && subsRes.data.results.length > 0) {
      const subId = subsRes.data.results[0].id
      // 2. Trigger Processing
      await submissionsAPI.process(subId)
      
      // 3. Start Polling
      submission.value = { id: subId, status: 'pending', current_engine: 'Starting pipeline...' }
      isUploading.value = false
      startPolling(subId)
    } else {
      throw new Error('Upload succeeded but no submission found in batch.')
    }
  } catch (err) {
    console.error('Upload Error:', err)
    errorMsg.value = err.response?.data?.error || err.message || 'فشل في رفع الوثيقة'
    isUploading.value = false
  }
}

function startPolling(subId) {
  stopPolling()
  pollInterval = setInterval(async () => {
    try {
      const res = await submissionsAPI.get(subId)
      submission.value = res.data
      
      // Stop polling if completed or failed
      if (['completed', 'failed', 'needs_review'].includes(submission.value.status)) {
        stopPolling()
      }
    } catch (err) {
      console.error('Polling error', err)
      stopPolling()
    }
  }, 2000)
}

function stopPolling() {
  if (pollInterval) {
    clearInterval(pollInterval)
    pollInterval = null
  }
}

function reset() {
  submission.value = null
  errorMsg.value = ''
  stopPolling()
}

function statusSeverity(status) {
  const map = { completed: 'success', needs_review: 'warning', failed: 'danger', pending: 'info', processing: 'info' }
  return map[status] || 'info'
}

function statusLabel(status) {
  const map = { completed: 'مكتمل (Completed)', needs_review: 'بحاجة للمراجعة (Review)', failed: 'فشل (Failed)', pending: 'انتظار (Pending)', processing: 'جاري المعالجة (Processing)' }
  return map[status] || status
}

function formatResults() {
  if (!submission.value) return ''
  const payload = {
    submission_id: submission.value.id,
    student_name: submission.value.student_name,
    overall_confidence: submission.value.overall_confidence,
    processing_time_ms: submission.value.processing_time_ms,
    alignment_result: submission.value.alignment_result,
    layout_result: submission.value.layout_result,
    omr_result: submission.value.omr_result,
    htr_result: submission.value.htr_result,
  }
  // Strip out null values to keep JSON clean
  for (const key in payload) {
    if (payload[key] === null || payload[key] === undefined) delete payload[key]
  }
  return JSON.stringify(payload, null, 2)
}
</script>
