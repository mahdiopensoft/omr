/**
 * Vue Router — Application routes with auth guards.
 */

import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/LoginView.vue'),
    meta: { guest: true },
  },
  {
    path: '/omr-demo',
    name: 'OmrDemo',
    component: () => import('../views/OmrDemoView.vue'),
  },
  {
    path: '/omr-workflow',
    name: 'OmrWorkflow',
    component: () => import('../views/OmrWorkflowView.vue'),
  },
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('../views/DashboardView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/exams',
    name: 'Exams',
    component: () => import('../views/ExamsView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/templates',
    name: 'Templates',
    component: () => import('../views/TemplatesView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/submissions',
    name: 'Submissions',
    component: () => import('../views/SubmissionsView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/submissions/:id',
    name: 'SubmissionDetail',
    component: () => import('../views/SubmissionDetailView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/review',
    name: 'Review',
    component: () => import('../views/ReviewView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/extraction/full',
    name: 'FullExtraction',
    component: () => import('../views/FullExtractionView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/extraction/:pathMatch(.*)*',
    name: 'ExtractionPlaceholder',
    component: () => import('../views/DashboardView.vue'),
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Auth guard
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')

  if (to.meta.requiresAuth && !token) {
    next({ name: 'Login' })
  } else if (to.meta.guest && token) {
    next({ name: 'Dashboard' })
  } else {
    next()
  }
})

export default router
