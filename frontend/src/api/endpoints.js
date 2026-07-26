/**
 * API endpoints — organized by module.
 */

import api from './client.js'

// ── Auth ──
export const authAPI = {
  login: (email, password) => api.post('/accounts/auth/login/', { email, password }),
  refresh: (refresh) => api.post('/accounts/auth/refresh/', { refresh }),
  register: (data) => api.post('/accounts/auth/register/', data),
  getProfile: () => api.get('/accounts/profile/'),
  updateProfile: (data) => api.patch('/accounts/profile/', data),
}

// ── Academics ──
export const departmentsAPI = {
  list: (params) => api.get('/academics/departments/', { params }),
  get: (id) => api.get(`/academics/departments/${id}/`),
  create: (data) => api.post('/academics/departments/', data),
  update: (id, data) => api.patch(`/academics/departments/${id}/`, data),
  delete: (id) => api.delete(`/academics/departments/${id}/`),
}

export const coursesAPI = {
  list: (params) => api.get('/academics/courses/', { params }),
  get: (id) => api.get(`/academics/courses/${id}/`),
  create: (data) => api.post('/academics/courses/', data),
  update: (id, data) => api.patch(`/academics/courses/${id}/`, data),
  delete: (id) => api.delete(`/academics/courses/${id}/`),
}

export const studentsAPI = {
  list: (params) => api.get('/academics/students/', { params }),
  get: (id) => api.get(`/academics/students/${id}/`),
  create: (data) => api.post('/academics/students/', data),
  update: (id, data) => api.patch(`/academics/students/${id}/`, data),
  delete: (id) => api.delete(`/academics/students/${id}/`),
}

export const examsAPI = {
  list: (params) => api.get('/academics/exams/', { params }),
  get: (id) => api.get(`/academics/exams/${id}/`),
  create: (data) => api.post('/academics/exams/', data),
  update: (id, data) => api.patch(`/academics/exams/${id}/`, data),
  delete: (id) => api.delete(`/academics/exams/${id}/`),
  setAnswerKey: (id, data) => api.post(`/academics/exams/${id}/answer-key/`, data),
}

// ── Templates ──
export const templatesAPI = {
  list: (params) => api.get('/templates/', { params }),
  get: (id) => api.get(`/templates/${id}/`),
  create: (data) => api.post('/templates/', data),
  update: (id, data) => api.patch(`/templates/${id}/`, data),
  delete: (id) => api.delete(`/templates/${id}/`),
  validate: (id) => api.post(`/templates/${id}/validate/`),
  generate: (data) => api.post('/templates/generate/', data),
  createVersion: (id, notes) => api.post(`/templates/${id}/create-version/`, { notes }),
}

// ── Submissions ──
export const submissionsAPI = {
  list: (params) => api.get('/submissions/papers/', { params }),
  get: (id) => api.get(`/submissions/papers/${id}/`),
  process: (id) => api.post(`/submissions/papers/${id}/process/`),
  bulkUpload: (formData) => api.post('/submissions/papers/bulk-upload/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
}

export const batchesAPI = {
  list: (params) => api.get('/submissions/batches/', { params }),
  get: (id) => api.get(`/submissions/batches/${id}/`),
  create: (data) => api.post('/submissions/batches/', data),
  process: (id) => api.post(`/submissions/batches/${id}/process/`),
}
