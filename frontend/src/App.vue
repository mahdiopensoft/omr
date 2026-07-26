<template>
  <div v-if="isAuthenticated" class="app-layout">
    <AppSidebar 
      :user="user" 
      @logout="handleLogout" 
    />
    
    <main class="main-content">
      <router-view />
    </main>
  </div>
  
  <div v-else>
    <router-view />
  </div>
</template>

<script setup>
import { onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth.js'
import { useTheme } from './composables/useTheme.js'
import AppSidebar from './components/layout/AppSidebar.vue'

const router = useRouter()
const authStore = useAuthStore()
const { initTheme, initDarkMode } = useTheme()

const isAuthenticated = computed(() => authStore.isAuthenticated)
const user = computed(() => authStore.user)

function handleLogout() {
  authStore.logout()
  router.push('/login')
}

onMounted(() => {
  authStore.initialize()
  initTheme()
  initDarkMode()
})
</script>
