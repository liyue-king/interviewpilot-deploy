import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/HomeView.vue'),
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { guest: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { guest: true },
  },
  {
    path: '/forgot-password',
    name: 'ForgotPassword',
    component: () => import('@/views/ForgotPasswordView.vue'),
    meta: { guest: true },
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/DashboardView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/interview/config',
    name: 'InterviewConfig',
    component: () => import('@/views/interview/ConfigView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/interview/:id',
    name: 'InterviewStage',
    component: () => import('@/views/interview/StageView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/interview/complete',
    name: 'InterviewComplete',
    component: () => import('@/views/interview/CompleteView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/resume/upload',
    name: 'ResumeUpload',
    component: () => import('@/views/resume/UploadView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/resume/interview/:id',
    name: 'ResumeInterview',
    component: () => import('@/views/resume/InterviewView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/hr/config',
    name: 'HrConfig',
    component: () => import('@/views/hr/ConfigView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/hr/reading/:id',
    name: 'HrReading',
    component: () => import('@/views/hr/ReadingView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/hr/interview/:id',
    name: 'HrInterview',
    component: () => import('@/views/resume/InterviewView.vue'),
    meta: { requiresAuth: true, hr: true },
  },
  {
    path: '/report/:id',
    name: 'Report',
    component: () => import('@/views/ReportView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/history',
    name: 'History',
    component: () => import('@/views/HistoryView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/analysis',
    name: 'Analysis',
    component: () => import('@/views/AnalysisView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('@/views/SettingsView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/orders',
    name: 'Orders',
    component: () => import('@/views/OrdersView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/pricing',
    name: 'Pricing',
    component: () => import('@/views/PricingView.vue'),
  },
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('@/views/AdminView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/assistant',
    name: 'Assistant',
    component: () => import('@/views/AssistantView.vue'),
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

// Navigation guard
router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('token')
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.meta.guest && token && (to.path === '/login' || to.path === '/register')) {
    next('/dashboard')
  } else if (to.path === '/' && token) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
