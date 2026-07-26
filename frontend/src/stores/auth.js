/**
 * Auth Store — Pinia store for authentication state.
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authAPI } from '../api/endpoints.js'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const loading = ref(false)
  const error = ref(null)

  const token = ref(localStorage.getItem('access_token'))
  const isAuthenticated = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const isTeacher = computed(() => user.value?.role === 'teacher')
  const isReviewer = computed(() => user.value?.role === 'reviewer')

  async function login(email, password) {
    loading.value = true
    error.value = null
    
    try {
      const { data } = await authAPI.login(email, password)
      localStorage.setItem('access_token', data.access)
      localStorage.setItem('refresh_token', data.refresh)
      token.value = data.access
      await fetchProfile()
      return true
    } catch (err) {
      error.value = err.response?.data?.detail || 'فشل تسجيل الدخول'
      return false
    } finally {
      loading.value = false
    }
  }

  async function fetchProfile() {
    try {
      const { data } = await authAPI.getProfile()
      user.value = data.data
    } catch (err) {
      user.value = null
    }
  }

  function logout() {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    token.value = null
    user.value = null
  }

  async function initialize() {
    if (isAuthenticated.value) {
      await fetchProfile()
    }
  }

  return {
    user, loading, error,
    isAuthenticated, isAdmin, isTeacher, isReviewer,
    login, logout, fetchProfile, initialize,
  }
})
