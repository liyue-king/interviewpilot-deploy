import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'Home', component: () => import('@/views/HomeView.vue') },
  { path: '/login', name: 'Login', component: () => import('@/views/LoginView.vue'), meta: { guest: true } },
  { path: '/register', name: 'Register', component: () => import('@/views/RegisterView.vue'), meta: { guest: true } },
  { path: '/dashboard', name: 'Dashboard', component: () => import('@/views/DashboardView.vue'), meta: { requiresAuth: true } },
  { path: '/interview/config', name: 'InterviewConfig', component: () => import('@/views/ConfigView.vue'), meta: { requiresAuth: true } },
  { path: '/interview/:id', name: 'InterviewStage', component: () => import('@/views/StageView.vue'), meta: { requiresAuth: true } },
  { path: '/report/:id', name: 'Report', component: () => import('@/views/ReportView.vue'), meta: { requiresAuth: true } },
  { path: '/history', name: 'History', component: () => import('@/views/HistoryView.vue'), meta: { requiresAuth: true } },
  { path: '/orders', name: 'Orders', component: () => import('@/views/OrdersView.vue'), meta: { requiresAuth: true } },
  { path: '/pricing', name: 'Pricing', component: () => import('@/views/PricingView.vue') },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('token')
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.meta.guest && token && (to.path === '/login' || to.path === '/register')) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
