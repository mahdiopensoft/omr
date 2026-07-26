<template>
  <div>
    <div class="topbar">
      <div>
        <h1 class="page-title">الاختبارات</h1>
        <p class="page-subtitle">إدارة الاختبارات ونماذج الإجابة</p>
      </div>
      <button class="btn btn-primary" @click="showCreate = true">
        + اختبار جديد
      </button>
    </div>

    <div class="card">
      <table class="data-table" v-if="exams.length">
        <thead>
          <tr>
            <th>الاختبار</th>
            <th>المادة</th>
            <th>النوع</th>
            <th>التاريخ</th>
            <th>الدرجة الكلية</th>
            <th>القالب</th>
            <th>الحالة</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="exam in exams" :key="exam.id">
            <td style="color: var(--color-text-primary); font-weight: 500;">{{ exam.name }}</td>
            <td>{{ exam.course_code }}</td>
            <td><span class="badge badge-info">{{ exam.exam_type }}</span></td>
            <td>{{ exam.exam_date }}</td>
            <td>{{ exam.total_marks }}</td>
            <td>
              <span v-if="exam.has_template" class="badge badge-success">مربوط</span>
              <span v-else class="badge badge-warning">غير مربوط</span>
            </td>
            <td>
              <span v-if="exam.is_published" class="badge badge-success">منشور</span>
              <span v-else class="badge badge-warning">مسودة</span>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-else class="text-center text-muted" style="padding: var(--space-xl);">لا توجد اختبارات</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { examsAPI } from '../api/endpoints.js'

const exams = ref([])
const showCreate = ref(false)

onMounted(async () => {
  try {
    const { data } = await examsAPI.list()
    exams.value = data.results || []
  } catch (err) {
    console.error('Failed to load exams:', err)
  }
})
</script>
