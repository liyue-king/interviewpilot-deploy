<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { getPaymentHistory, getPaymentStatus, queryPaymentStatus, continuePayment } from '@/api'
import AppNav from '@/components/layout/AppNav.vue'
import AppFooter from '@/components/layout/AppFooter.vue'

const route = useRoute()
const userStore = useUserStore()

const orders = ref([])
const loading = ref(true)
const querying = ref(false)
const showSuccessBanner = ref(false)

const statusLabels = {
  WAIT_BUYER_PAY: '待支付',
  TRADE_SUCCESS: '已支付',
  TRADE_CLOSED: '已关闭',
}
const statusClasses = {
  WAIT_BUYER_PAY: 'tag-warning',
  TRADE_SUCCESS: 'tag-success',
  TRADE_CLOSED: 'tag-default',
}

onMounted(async () => {
  await loadOrders()

  // 从支付宝返回时自动查询支付状态
  const orderNo = route.query.out_trade_no
  if (orderNo) {
    await checkPaymentStatus(orderNo)
  }
})

async function loadOrders() {
  try {
    loading.value = true
    const res = await getPaymentHistory()
    orders.value = res.data?.items || []
  } catch {
    orders.value = []
  } finally {
    loading.value = false
  }
}

async function checkPaymentStatus(orderNo) {
  try {
    querying.value = true
    const res = await queryPaymentStatus(orderNo)
    if (res.code === 0 && res.data?.status === 'TRADE_SUCCESS') {
      showSuccessBanner.value = true
      await userStore.fetchUserInfo()
      ElMessage.success('支付成功！会员权益已激活')
      setTimeout(() => { showSuccessBanner.value = false }, 8000)
    }
    await loadOrders()
  } catch {
    // fallback: 本地查一下
    try {
      const res2 = await getPaymentStatus(orderNo)
      if (res2.code === 0 && res2.data?.status === 'TRADE_SUCCESS') {
        showSuccessBanner.value = true
        await userStore.fetchUserInfo()
        ElMessage.success('支付成功！会员权益已激活')
        setTimeout(() => { showSuccessBanner.value = false }, 8000)
      }
    } catch { /* ignore */ }
    await loadOrders()
  } finally {
    querying.value = false
  }
}

async function handleQuery(orderNo) {
  try {
    querying.value = true
    const res = await queryPaymentStatus(orderNo)
    if (res.code === 0 && res.data?.status === 'TRADE_SUCCESS') {
      showSuccessBanner.value = true
      await userStore.fetchUserInfo()
      ElMessage.success('支付成功！会员权益已激活')
      setTimeout(() => { showSuccessBanner.value = false }, 8000)
    } else {
      ElMessage.info(res.message || '查询成功')
    }
    await loadOrders()
  } catch {
    ElMessage.error('查询失败，请稍后重试')
  } finally {
    querying.value = false
  }
}

async function handleContinue(orderNo) {
  try {
    const res = await continuePayment(orderNo)
    if (res.code === 0 && res.data?.pay_url) {
      window.open(res.data.pay_url, '_blank')
      ElMessage.success('已重新生成支付链接')
    } else {
      ElMessage.error(res.message || '操作失败')
    }
  } catch {
    ElMessage.error('操作失败，请稍后重试')
  }
}

function formatDate(d) {
  if (!d) return '--'
  return new Date(d).toLocaleString('zh-CN')
}
</script>

<template>
  <div class="orders-page">
    <AppNav />

    <div class="page-bg">
      <div class="glow glow-1"></div>
      <div class="grid-overlay"></div>
    </div>

    <main class="page-wrap">
      <div class="container">
        <!-- 支付成功横幅 -->
        <transition name="fade">
          <div v-if="showSuccessBanner" class="success-banner">
            <div class="success-icon">
              <span class="material-symbols-outlined">celebration</span>
            </div>
            <div class="success-text">
              <h3>支付成功！</h3>
              <p>会员权益已激活，现在可以享受无限次模拟面试、深度评分等专属功能</p>
            </div>
            <div class="member-badge-big">
              <span class="material-symbols-outlined">workspace_premium</span>
              <span>已升级为会员</span>
            </div>
          </div>
        </transition>

        <!-- 页面头部 -->
        <header class="page-header fade-in-up">
          <div class="header-badge">
            <span class="material-symbols-outlined" style="font-size: 14px">receipt_long</span>
            <span>我的订单</span>
          </div>
          <h1 class="page-title">订单记录</h1>
          <p class="page-subtitle">查看和管理你的支付订单</p>
        </header>

        <!-- 加载状态 -->
        <div v-if="loading" class="loading-wrap">
          <div class="spinner"></div>
          <p>加载中…</p>
        </div>

        <!-- 空状态 -->
        <div v-else-if="orders.length === 0" class="empty-state fade-in-up">
          <span class="material-symbols-outlined empty-icon">inbox</span>
          <h3>暂无订单</h3>
          <p>你还没有创建过任何订单</p>
          <router-link to="/pricing" class="btn btn-primary">去升级</router-link>
        </div>

        <!-- 订单列表 -->
        <div v-else class="orders-list fade-in-up">
          <div v-for="order in orders" :key="order.order_no" class="order-card">
            <div class="order-main">
              <div class="order-info">
                <h4 class="order-subject">{{ order.subject }}</h4>
                <div class="order-meta">
                  <span class="order-no">订单号：{{ order.order_no }}</span>
                  <span>创建时间：{{ formatDate(order.create_time) }}</span>
                  <span v-if="order.paid_at">支付时间：{{ formatDate(order.paid_at) }}</span>
                </div>
              </div>
              <div class="order-right">
                <span class="order-amount">&yen;{{ order.amount }}</span>
                <span class="tag" :class="statusClasses[order.status] || 'tag-default'">
                  {{ statusLabels[order.status] || order.status }}
                </span>
              </div>
            </div>
            <div class="order-actions" v-if="order.status === 'WAIT_BUYER_PAY'">
              <button class="btn btn-sm btn-outline" :disabled="querying" @click="handleQuery(order.order_no)">
                <span class="material-symbols-outlined" style="font-size: 16px">refresh</span>
                查询状态
              </button>
              <button class="btn btn-sm btn-primary" :disabled="querying" @click="handleContinue(order.order_no)">
                <span class="material-symbols-outlined" style="font-size: 16px">payment</span>
                继续支付
              </button>
            </div>
          </div>
        </div>
      </div>
    </main>

    <AppFooter />
  </div>
</template>

<style scoped>
.orders-page {
  min-height: 100vh;
  position: relative;
  background: var(--bg-base);
  overflow: hidden;
}

.page-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
  pointer-events: none;
}
.glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(120px);
  animation: float 14s ease-in-out infinite;
}
.glow-1 {
  top: -15%;
  left: -10%;
  width: 50%;
  height: 55%;
  background: radial-gradient(ellipse, var(--primary-glow), transparent 60%);
}
.grid-overlay {
  position: absolute;
  inset: 0;
  background-image: linear-gradient(rgba(255, 255, 255, 0.02) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.02) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: radial-gradient(ellipse at center, #000 30%, transparent 75%);
}

.page-wrap {
  position: relative;
  z-index: 1;
  padding-top: 72px;
  padding-bottom: 96px;
}

.container {
  max-width: 820px;
  margin: 0 auto;
  padding: 0 24px;
}

/* ── Success Banner ── */
.success-banner {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 24px 28px;
  margin-bottom: 40px;
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.12), rgba(16, 185, 129, 0.04));
  border: 1px solid rgba(16, 185, 129, 0.3);
  border-radius: var(--radius-lg);
  animation: pulse-border 2s ease-in-out infinite;
}
@keyframes pulse-border {
  0%, 100% { border-color: rgba(16, 185, 129, 0.3); }
  50% { border-color: rgba(16, 185, 129, 0.7); }
}
.success-icon {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--gradient-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.success-icon .material-symbols-outlined {
  font-size: 28px;
  color: #fff;
}
.success-text h3 {
  font-size: 20px;
  font-weight: 700;
  color: var(--accent);
  margin-bottom: 4px;
}
.success-text p {
  font-size: 14px;
  color: var(--text-secondary);
  margin: 0;
}
.member-badge-big {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 20px;
  border-radius: var(--radius-full);
  background: var(--gradient-primary);
  color: #fff;
  font-size: 14px;
  font-weight: 700;
  white-space: nowrap;
  flex-shrink: 0;
  margin-left: auto;
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.45);
}

/* ── Header ── */
.page-header {
  text-align: center;
  margin-bottom: 40px;
}
.header-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 14px;
  border-radius: var(--radius-full);
  background: var(--primary-soft);
  border: 1px solid var(--border-primary);
  font-size: 12px;
  font-weight: 700;
  color: var(--primary-light);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-bottom: 16px;
}
.page-title {
  font-size: 36px;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  margin-bottom: 8px;
}
.page-subtitle {
  font-size: 16px;
  color: var(--text-secondary);
}

/* ── Loading ── */
.loading-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  padding: 80px 0;
  color: var(--text-muted);
}

/* ── Empty ── */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 80px 0;
  text-align: center;
}
.empty-icon {
  font-size: 64px;
  color: var(--text-muted);
  margin-bottom: 16px;
}
.empty-state h3 {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.empty-state p {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 24px;
}

/* ── Orders List ── */
.orders-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.order-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 20px 24px;
  transition: var(--transition);
}
.order-card:hover {
  border-color: var(--border-strong);
}
.order-main {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}
.order-subject {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.order-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  font-size: 13px;
  color: var(--text-muted);
}
.order-no {
  font-family: var(--font-mono);
  font-size: 12px;
}
.order-right {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
  flex-shrink: 0;
}
.order-amount {
  font-size: 22px;
  font-weight: 700;
  color: var(--primary-light);
  font-family: var(--font-mono);
}
.order-actions {
  display: flex;
  gap: 10px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
  justify-content: flex-end;
}
.btn-sm {
  height: 34px;
  padding: 0 14px;
  font-size: 13px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

/* ── Tags ── */
.tag {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border-radius: var(--radius-full);
  font-size: 12px;
  font-weight: 600;
}
.tag-success {
  background: rgba(16, 185, 129, 0.12);
  color: var(--accent);
}
.tag-warning {
  background: rgba(245, 158, 11, 0.12);
  color: var(--warning);
}
.tag-default {
  background: var(--bg-elevated);
  color: var(--text-muted);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.4s, transform 0.4s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(-16px);
}

@media (max-width: 640px) {
  .success-banner {
    flex-direction: column;
    text-align: center;
    padding: 20px;
  }
  .member-badge-big {
    margin-left: 0;
  }
  .order-main {
    flex-direction: column;
  }
  .order-right {
    flex-direction: row;
    align-items: center;
    width: 100%;
    justify-content: space-between;
  }
  .order-actions {
    flex-direction: column;
  }
}
</style>
