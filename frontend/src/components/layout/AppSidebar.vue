<template>
  <aside class="sidebar">
    <!-- Header / System Switcher -->
    <div class="sidebar-header" style="position: relative;">
      <button @click="isSystemsMenuOpen = !isSystemsMenuOpen" class="sidebar-logo" style="width: 100%; display: flex; align-items: center; justify-content: space-between; background: transparent; border: none; cursor: pointer; color: inherit; font-family: inherit; padding: 0;">
        <div style="display: flex; align-items: center; gap: var(--space-sm);">
          <Bot class="icon" />
          <span style="font-weight: 800; font-size: 1.1rem;">{{ currentSystem }}</span>
        </div>
        <ChevronDown style="width: 18px; height: 18px; opacity: 0.7; transition: transform 0.2s;" :style="{ transform: isSystemsMenuOpen ? 'rotate(180deg)' : 'rotate(0deg)' }" />
      </button>

      <!-- Dropdown Menu -->
      <div v-if="isSystemsMenuOpen" class="card" style="position: absolute; top: 100%; left: var(--space-lg); right: var(--space-lg); margin-top: var(--space-xs); padding: var(--space-xs); z-index: 100; box-shadow: var(--shadow-lg);">
        <button @click="switchSystem('نظام التصحيح الآلي', '/')" style="width: 100%; text-align: right; padding: var(--space-sm) var(--space-md); background: transparent; border: none; color: var(--color-text); cursor: pointer; border-radius: var(--radius-sm); font-weight: 600; display: flex; align-items: center; gap: var(--space-sm);" :style="{ background: currentSystem === 'نظام التصحيح الآلي' ? 'var(--color-bg-glass)' : 'transparent' }">
          <Bot style="width: 16px; height: 16px;" />
          نظام التصحيح الآلي
        </button>
        <button @click="switchSystem('نظام الاستخراج', '/extraction')" style="width: 100%; text-align: right; padding: var(--space-sm) var(--space-md); background: transparent; border: none; color: var(--color-text); cursor: pointer; border-radius: var(--radius-sm); font-weight: 600; margin-top: 4px; display: flex; align-items: center; gap: var(--space-sm);" :style="{ background: currentSystem === 'نظام الاستخراج' ? 'var(--color-bg-glass)' : 'transparent' }">
          <Database style="width: 16px; height: 16px;" />
          نظام الاستخراج
        </button>
      </div>
    </div>

    <!-- Navigation -->
    <nav class="sidebar-nav">
      <template v-for="item in activeMenuItems" :key="item.label">
        <div v-if="item.type === 'divider'" style="font-size: 0.7rem; font-weight: 800; color: var(--color-text-secondary); margin: var(--space-lg) var(--space-md) var(--space-xs) 0; opacity: 0.6;">
          {{ item.label }}
        </div>
        <router-link 
          v-else
          :to="item.to" 
          class="nav-item"
          active-class="active"
        >
          <component :is="item.icon" class="icon" style="width: 18px; height: 18px;" />
          {{ item.label }}
        </router-link>
      </template>
    </nav>

    <!-- Footer Settings & User -->
    <div style="padding: var(--space-lg); border-top: 1px solid var(--color-border); display: flex; flex-direction: column; gap: var(--space-md);">
      <div style="text-align: center; font-size: 0.875rem; font-weight: 700; color: var(--color-text-secondary);">
        {{ user?.full_name || 'مدير النظام' }}
      </div>
      
      <button class="btn btn-outline flex items-center justify-center gap-sm" style="width: 100%" @click="toggleTheme">
        <Sun v-if="isDark" style="width: 16px; height: 16px;" />
        <Moon v-else style="width: 16px; height: 16px;" />
        {{ isDark ? 'الوضع المضيء' : 'الوضع المظلم' }}
      </button>

      <button class="btn btn-danger flex items-center justify-center gap-sm" style="width: 100%" @click="$emit('logout')">
        <LogOut style="width: 16px; height: 16px;" />
        تسجيل الخروج
      </button>
    </div>
  </aside>
</template>

<script setup>
import { computed, ref, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { 
  Bot, 
  LayoutDashboard, 
  FileText, 
  LayoutTemplate, 
  Inbox, 
  CheckCircle,
  Sun,
  Moon,
  LogOut,
  ChevronDown,
  Database,
  Rocket, 
  Sparkles, 
  Grid, 
  Layout, 
  ScanSearch, 
  Maximize, 
  Layers, 
  GitMerge, 
  CheckSquare, 
  Filter, 
  AlignJustify, 
  FileSignature, 
  LineChart, 
  TextSelect, 
  ShieldCheck, 
  EyeOff, 
  ServerCog, 
  Cpu
} from 'lucide-vue-next'

defineProps({
  user: Object
})

defineEmits(['logout'])

const router = useRouter()

const isDark = computed(() => !document.documentElement.classList.contains('light'))
const isSystemsMenuOpen = ref(false)
const currentSystem = ref('نظام التصحيح الآلي')

function toggleTheme() {
  if (document.documentElement.classList.contains('light')) {
    document.documentElement.classList.remove('light')
    localStorage.setItem('theme', 'dark')
  } else {
    document.documentElement.classList.add('light')
    localStorage.setItem('theme', 'light')
  }
}

function switchSystem(name, route) {
  currentSystem.value = name
  isSystemsMenuOpen.value = false
  router.push(route)
}

// Close dropdown when clicking outside
function handleClickOutside(event) {
  const header = document.querySelector('.sidebar-header')
  if (header && !header.contains(event.target)) {
    isSystemsMenuOpen.value = false
  }
}

onMounted(() => {
  document.addEventListener('click', handleClickOutside)
})

onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside)
})

// Automatically update the system name based on the active route
const route = useRoute()
watch(() => route.path, (newPath) => {
  if (newPath.startsWith('/extraction')) {
    currentSystem.value = 'نظام الاستخراج'
  } else {
    currentSystem.value = 'نظام التصحيح الآلي'
  }
}, { immediate: true })

const gradingMenu = [
  { label: 'لوحة التحكم', to: '/', icon: LayoutDashboard },
  { label: 'الاختبارات', to: '/exams', icon: FileText },
  { label: 'القوالب', to: '/templates', icon: LayoutTemplate },
  { label: 'الأوراق', to: '/submissions', icon: Inbox },
  { label: 'المراجعة البشرية', to: '/review', icon: CheckCircle }
]

const extractionMenu = [
  { label: 'الاستخراج الشامل', to: '/extraction/full', icon: Rocket },
  { type: 'divider', label: 'مختبر معالجة الصور' },
  { label: 'ترميم الوثائق', to: '/extraction/restoration', icon: Sparkles },
  { label: 'وزن القوالب', to: '/extraction/alignment', icon: Grid },
  { type: 'divider', label: 'مختبر الفهم والتخطيط' },
  { label: 'تحليل التخطيط', to: '/extraction/layout', icon: Layout },
  { label: 'كشف النصوص', to: '/extraction/detection', icon: ScanSearch },
  { label: 'التوسيع الديناميكي', to: '/extraction/dynamic-roi', icon: Maximize },
  { type: 'divider', label: 'مختبر القص والتوجيه' },
  { label: 'مصنف المحتوى', to: '/extraction/classifier', icon: Layers },
  { label: 'الموجه الذكي', to: '/extraction/router', icon: GitMerge },
  { type: 'divider', label: 'مختبر القراءة والتعرف' },
  { label: 'قراءة الخيارات (OMR)', to: '/extraction/omr', icon: CheckSquare },
  { label: 'المعالجة المسبقة', to: '/extraction/preprocessing', icon: Filter },
  { label: 'تقطيع الأسطر', to: '/extraction/segmentation', icon: AlignJustify },
  { label: 'محرك القراءة (HTR)', to: '/extraction/htr', icon: FileSignature },
  { label: 'تقييم القراءة', to: '/extraction/evaluation', icon: LineChart },
  { label: 'توحيد النصوص', to: '/extraction/normalization', icon: TextSelect },
  { type: 'divider', label: 'مختبر التحقق' },
  { label: 'التحقق من البيانات', to: '/extraction/verification', icon: ShieldCheck },
  { label: 'كشف الهلوسة', to: '/extraction/hallucination', icon: EyeOff },
  { type: 'divider', label: 'إدارة المحركات' },
  { label: 'سجل المزودين', to: '/extraction/registry', icon: ServerCog },
  { label: 'مدير النماذج', to: '/extraction/models', icon: Cpu }
]

const activeMenuItems = computed(() => {
  return currentSystem.value === 'نظام الاستخراج' ? extractionMenu : gradingMenu
})
</script>
