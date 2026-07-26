<template>
  <div class="dashboard-wrapper" style="display: flex; flex-direction: column; gap: var(--space-xl);">
    <div style="display: flex; justify-content: space-between; align-items: center;">
      <div>
        <h1 style="font-size: 1.875rem; font-weight: 800; margin-bottom: var(--space-xs);">لوحة التحكم</h1>
        <p style="color: var(--color-text-secondary); font-weight: 600;">نظرة عامة على حالة النظام والتصحيح</p>
      </div>
    </div>

    <!-- Stats Grid -->
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: var(--space-lg);">
      
      <div class="card" style="border-right: 4px solid #3b82f6;">
        <div style="display: flex; align-items: center; gap: var(--space-md);">
          <div style="width: 56px; height: 56px; border-radius: var(--radius-md); background: var(--color-info-bg); color: #3b82f6; display: flex; align-items: center; justify-content: center;">
            <FileText style="width: 28px; height: 28px;" />
          </div>
          <div>
            <div style="font-size: 1.875rem; font-weight: 800;">{{ stats.total_exams }}</div>
            <div style="font-size: 0.875rem; font-weight: 700; color: var(--color-text-secondary);">إجمالي الاختبارات</div>
          </div>
        </div>
      </div>

      <div class="card" style="border-right: 4px solid #8b5cf6;">
        <div style="display: flex; align-items: center; gap: var(--space-md);">
          <div style="width: 56px; height: 56px; border-radius: var(--radius-md); background: rgba(139, 92, 246, 0.12); color: #8b5cf6; display: flex; align-items: center; justify-content: center;">
            <Inbox style="width: 28px; height: 28px;" />
          </div>
          <div>
            <div style="font-size: 1.875rem; font-weight: 800;">{{ stats.total_submissions }}</div>
            <div style="font-size: 0.875rem; font-weight: 700; color: var(--color-text-secondary);">أوراق مرفوعة</div>
          </div>
        </div>
      </div>

      <div class="card" style="border-right: 4px solid #10b981;">
        <div style="display: flex; align-items: center; gap: var(--space-md);">
          <div style="width: 56px; height: 56px; border-radius: var(--radius-md); background: var(--color-success-bg); color: #10b981; display: flex; align-items: center; justify-content: center;">
            <CheckCircle style="width: 28px; height: 28px;" />
          </div>
          <div>
            <div style="font-size: 1.875rem; font-weight: 800;">{{ stats.completed }}</div>
            <div style="font-size: 0.875rem; font-weight: 700; color: var(--color-text-secondary);">مكتملة بنجاح</div>
          </div>
        </div>
      </div>

      <div class="card" style="border-right: 4px solid #f59e0b;">
        <div style="display: flex; align-items: center; gap: var(--space-md);">
          <div style="width: 56px; height: 56px; border-radius: var(--radius-md); background: var(--color-warning-bg); color: #f59e0b; display: flex; align-items: center; justify-content: center;">
            <Clock style="width: 28px; height: 28px;" />
          </div>
          <div>
            <div style="font-size: 1.875rem; font-weight: 800;">{{ stats.needs_review }}</div>
            <div style="font-size: 0.875rem; font-weight: 700; color: var(--color-text-secondary);">بانتظار المراجعة</div>
          </div>
        </div>
      </div>

    </div>

    <!-- OMR Workflow Shortcut -->
    <div class="card" style="border: 1px solid rgba(79,142,247,.25); background: linear-gradient(135deg,rgba(79,142,247,.08),rgba(108,99,255,.08)); cursor:pointer; transition:all .3s;"
         @click="$router.push('/omr-workflow')"
         @mouseenter="e => e.currentTarget.style.transform='translateY(-2px)'"
         @mouseleave="e => e.currentTarget.style.transform=''">
      <div style="display:flex; align-items:center; gap:1.2rem; flex-wrap:wrap;">
        <div style="width:60px;height:60px;border-radius:16px;background:linear-gradient(135deg,#4f8ef7,#6c63ff);display:flex;align-items:center;justify-content:center;box-shadow:0 4px 20px rgba(79,142,247,.4);flex-shrink:0;">
          <svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2">
            <circle cx="12" cy="12" r="10"/><path d="M8 12l3 3 5-5"/>
          </svg>
        </div>
        <div style="flex:1;">
          <div style="font-size:1.15rem;font-weight:800;color:#cdd6f4;margin-bottom:.3rem;">نظام التصحيح الضوئي OMR</div>
          <div style="color:#8892b0;font-size:.85rem;">تصدير ورقة الإجابة · رفع الورقة المعبأة · تصحيح فوري بالذكاء الاصطناعي</div>
        </div>
        <div style="color:#4f8ef7;font-size:1.5rem;">←</div>
      </div>
    </div>

    <!-- Recent Submissions Table -->
    <div class="card">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-lg);">
        <span style="font-size: 1.25rem; font-weight: 700;">آخر الأوراق المعالجة</span>
        <button class="btn btn-outline" @click="$router.push('/submissions')" style="font-size: 0.875rem; padding: var(--space-xs) var(--space-sm);">عرض الكل</button>
      </div>
      
      <div style="overflow-x: auto;">
        <table v-if="recentSubmissions.length" style="width: 100%; border-collapse: collapse; text-align: right;">
          <thead>
            <tr style="border-bottom: 1px solid var(--color-border); color: var(--color-text-secondary);">
              <th style="padding: var(--space-md); font-weight: 600;">الطالب</th>
              <th style="padding: var(--space-md); font-weight: 600;">الاختبار</th>
              <th style="padding: var(--space-md); font-weight: 600;">الحالة</th>
              <th style="padding: var(--space-md); font-weight: 600;">الدرجة</th>
              <th style="padding: var(--space-md); font-weight: 600;">الثقة</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="sub in recentSubmissions" :key="sub.id" style="border-bottom: 1px solid var(--color-border); transition: background 0.2s;">
              <td style="padding: var(--space-md); font-weight: 700;">{{ sub.student_name || 'غير محدد' }}</td>
              <td style="padding: var(--space-md);">{{ sub.exam_name }}</td>
              <td style="padding: var(--space-md);">
                <span :class="['badge', 'badge-' + statusSeverity(sub.status)]">{{ statusLabel(sub.status) }}</span>
              </td>
              <td style="padding: var(--space-md); font-weight: 800; font-size: 1.125rem;">{{ sub.total_score ?? '—' }}</td>
              <td style="padding: var(--space-md);">
                <div v-if="sub.overall_confidence != null" style="display: flex; align-items: center; gap: var(--space-sm);">
                  <div style="flex: 1; height: 8px; background: var(--color-bg-secondary); border-radius: 4px; overflow: hidden; width: 100px;">
                    <div :style="{ width: Math.round(sub.overall_confidence * 100) + '%', height: '100%', background: getConfidenceColor(sub.overall_confidence) }"></div>
                  </div>
                  <span style="font-size: 0.75rem; font-weight: 700; color: var(--color-text-secondary);">{{ Math.round(sub.overall_confidence * 100) }}%</span>
                </div>
                <span v-else style="color: var(--color-text-secondary); font-weight: 700;">—</span>
              </td>
            </tr>
          </tbody>
        </table>

        <div v-else style="display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 3rem; color: var(--color-text-secondary);">
          <Inbox style="width: 64px; height: 64px; margin-bottom: var(--space-md); opacity: 0.5;" />
          <p style="font-weight: 700;">لا توجد أوراق معالجة حتى الآن</p>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { submissionsAPI, examsAPI } from '../api/endpoints.js'
import { FileText, Inbox, CheckCircle, Clock } from 'lucide-vue-next'

const stats = ref({
  total_exams: 0,
  total_submissions: 0,
  completed: 0,
  needs_review: 0,
  failed: 0,
})

const recentSubmissions = ref([])

function statusSeverity(status) {
  const map = {
    completed: 'success',
    needs_review: 'warning',
    failed: 'danger',
    pending: 'info',
    processing: 'info',
  }
  return map[status] || 'info'
}

function statusLabel(status) {
  const map = {
    completed: 'مكتمل',
    needs_review: 'مراجعة',
    failed: 'فشل',
    pending: 'انتظار',
    processing: 'معالجة',
    reviewed: 'مراجعة نهائية',
  }
  return map[status] || status
}

function getConfidenceColor(conf) {
  if (conf >= 0.8) return '#10b981'
  if (conf >= 0.5) return '#f59e0b'
  return '#ef4444'
}

onMounted(async () => {
  try {
    const [examsRes, subsRes] = await Promise.all([
      examsAPI.list(),
      submissionsAPI.list({ ordering: '-created_at', page_size: 10 }),
    ])

    stats.value.total_exams = examsRes.data.count || examsRes.data.results?.length || 0

    const subs = subsRes.data.results || []
    recentSubmissions.value = subs
    stats.value.total_submissions = subsRes.data.count || subs.length
    stats.value.completed = subs.filter(s => s.status === 'completed').length
    stats.value.needs_review = subs.filter(s => s.status === 'needs_review').length
    stats.value.failed = subs.filter(s => s.status === 'failed').length
  } catch (err) {
    console.error('Dashboard load error:', err)
  }
})
</script>

<style scoped>
.badge {
  display: inline-block;
  padding: 0.25rem 0.5rem;
  border-radius: var(--radius-sm);
  font-size: 0.75rem;
  font-weight: 700;
}
.badge-success { background: var(--color-success-bg); color: #10b981; }
.badge-warning { background: var(--color-warning-bg); color: #f59e0b; }
.badge-danger { background: var(--color-danger-bg); color: #ef4444; }
.badge-info { background: var(--color-info-bg); color: #3b82f6; }
</style>
