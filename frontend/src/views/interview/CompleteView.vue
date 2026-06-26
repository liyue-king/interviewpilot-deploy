<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getInterviewStatus } from '@/api'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { CopyDocument, TrendCharts } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const copied = ref(false)
const scoreAnimated = ref(0)
const showContent = ref(false)
const loading = ref(true)

const interviewId = computed(() => route.query.id)
const summary = ref({})

function animateScore(target) {
  let current = 0
  const step = Math.max(1, Math.ceil(target / 40))
  const interval = setInterval(() => {
    current += step
    if (current >= target) { current = target; clearInterval(interval) }
    scoreAnimated.value = current
  }, 30)
}

onMounted(async () => {
  if (interviewId.value) {
    try {
      const res = await getInterviewStatus(parseInt(interviewId.value))
      if (res.code === 0 && res.data) {
        summary.value = res.data
      }
    } catch {}
  }
  showContent.value = true
  loading.value = false
  const target = summary.value.total_score || 0
  if (target > 0) animateScore(target)
})

const scoreLabel = computed(() => {
  const s = scoreAnimated.value
  if (s >= 85) return '表现优异'
  if (s >= 70) return '表现良好'
  return '继续努力'
})

const durationLabel = computed(() => {
  const m = summary.value.duration_minutes || 0
  if (m <= 15) return '节奏紧凑'
  if (m <= 25) return '节奏稳健'
  return '深思熟虑'
})

function copyLink() {
  const link = `${window.location.origin}/report/${interviewId.value}`
  navigator.clipboard.writeText(link).then(() => {
    copied.value = true
    setTimeout(() => (copied.value = false), 2000)
  })
}

function goToDashboard() { router.push('/dashboard') }
function goToReport() { router.push(`/report/${interviewId.value}`) }
function restartInterview() { router.push('/interview/config') }
</script>

<template>
  <div class="complete-page">
    <TopNav />
    <main class="complete-main">
      <Transition name="scale-in">
        <div v-if="showContent" class="header-section">
          <svg class="checkmark-svg" viewBox="0 0 52 52" xmlns="http://www.w3.org/2000/svg">
            <circle class="checkmark-circle" cx="26" cy="26" fill="none" r="25"></circle>
            <path class="checkmark-check" d="M14.1 27.2l7.1 7.2 16.7-16.8" fill="none"></path>
          </svg>
          <h1 class="complete-title">面试完成！</h1>
          <p class="complete-subtitle" v-if="loading">正在加载结果...</p>
          <p class="complete-subtitle" v-else>做得好，继续保持。坚持不懈是掌握技术技能并获得下一份工作的关键。</p>
        </div>
      </Transition>

      <Transition name="slide-up">
        <div v-if="showContent" class="stats-grid">
          <div class="stat-card">
            <span class="stat-label">综合评分</span>
            <span class="stat-value">{{ scoreAnimated || '--' }}</span>
            <span class="stat-sub">{{ scoreLabel }}</span>
          </div>
          <div class="stat-card">
            <span class="stat-label">面试用时</span>
            <span class="stat-value">{{ summary.duration_minutes || 0 }}<span class="stat-unit">分钟</span></span>
            <span class="stat-sub">{{ durationLabel }}</span>
          </div>
          <div class="stat-card">
            <span class="stat-label">完成题目</span>
            <span class="stat-value">{{ summary.completed_rounds || 0 }}/{{ summary.total_rounds || 5 }}</span>
            <span class="stat-sub">{{ (summary.completed_rounds || 0) >= (summary.total_rounds || 5) ? '完整参与' : '提前结束' }}</span>
          </div>
        </div>
      </Transition>

      <Transition name="slide-up">
        <div v-if="showContent && summary.summary" class="feedback-section">
          <div class="feedback-card">
            <div class="feedback-accent"></div>
            <div class="feedback-header">
              <span class="material-symbols-outlined filled" style="color: var(--primary);">auto_awesome</span>
              <h3 class="feedback-title">AI 快速反馈</h3>
            </div>
            <blockquote class="feedback-text">{{ summary.summary }}</blockquote>
          </div>
        </div>
      </Transition>

      <Transition name="slide-up">
        <div v-if="showContent" class="actions">
          <el-button type="primary" class="btn-primary" size="large" @click="goToReport">
            <span>查看详细报告</span>
            <el-icon><TrendCharts /></el-icon>
          </el-button>
          <div class="actions-secondary">
            <el-button class="btn-secondary" size="large" @click="restartInterview">再试一次</el-button>
            <el-button class="btn-secondary" size="large" @click="goToDashboard">返回控制台</el-button>
          </div>
        </div>
      </Transition>

      <Transition name="slide-up">
        <div v-if="showContent" class="share-section">
          <div class="share-divider"><span>分享你的成绩</span></div>
          <div class="share-row">
            <button class="btn-copy" @click="copyLink" :class="{ copied }">
              <el-icon :size="16"><CopyDocument /></el-icon>
              <span>{{ copied ? '已复制!' : '复制面试链接' }}</span>
            </button>
          </div>
        </div>
      </Transition>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.complete-page {
  min-height: 100vh;
  background: var(--bg-base);
  padding-top: 72px;
  padding-bottom: 48px;
}

.complete-main {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
}

/* ── Header ── */
.header-section {
  text-align: center;
  margin-bottom: 48px;
}

.checkmark-svg {
  width: 100px;
  height: 100px;
  margin: 0 auto 24px;
}

.checkmark-circle {
  stroke-dasharray: 166;
  stroke-dashoffset: 166;
  stroke-width: 2;
  stroke: var(--primary);
  fill: none;
  animation: stroke 0.6s cubic-bezier(0.65, 0, 0.45, 1) forwards;
}

.checkmark-check {
  transform-origin: 50% 50%;
  stroke-dasharray: 48;
  stroke-dashoffset: 48;
  stroke: var(--primary);
  stroke-width: 2;
  animation: stroke 0.3s cubic-bezier(0.65, 0, 0.45, 1) 0.8s forwards;
}

@keyframes stroke {
  100% { stroke-dashoffset: 0; }
}

@keyframes scale {
  0%, 100% { transform: none; }
  50% { transform: scale3d(1.1, 1.1, 1); }
}

@keyframes fill {
  100% { box-shadow: inset 0px 0px 0px 50px transparent; }
}

.complete-title {
  font-size: 32px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.complete-subtitle {
  font-size: 16px;
  color: var(--text-secondary);
  max-width: 480px;
  line-height: 1.6;
}

/* ── Stats ── */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
  width: 100%;
  max-width: 800px;
  margin-bottom: 32px;
}

.stat-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow-card);
  transition: transform 0.2s ease, background-color 0.2s ease;
}

.stat-card:hover {
  background-color: var(--bg-hover);
}

.stat-label {
  font-size: 12px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-weight: 600;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 48px;
  font-weight: 700;
  color: var(--primary);
  line-height: 1;
}

.stat-unit {
  font-size: 20px;
  color: var(--text-secondary);
  font-weight: 500;
  margin-left: 4px;
}

.stat-sub {
  font-size: 14px;
  color: var(--text-secondary);
  margin-top: 8px;
}

/* ── Feedback ── */
.feedback-section {
  width: 100%;
  max-width: 800px;
  margin-bottom: 32px;
}

.feedback-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 24px;
  box-shadow: var(--shadow-card);
  position: relative;
  overflow: hidden;
}

.feedback-accent {
  position: absolute;
  top: 0;
  left: 0;
  width: 4px;
  height: 100%;
  background: var(--primary);
}

.feedback-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
}

.feedback-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}

.feedback-text {
  font-size: 16px;
  color: var(--text-secondary);
  line-height: 1.8;
  font-style: italic;
}

/* ── Actions ── */
.actions {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  margin-bottom: 32px;
}

.btn-primary {
  width: 100%;
  max-width: 320px;
  height: 52px !important;
  font-size: 16px !important;
  font-weight: 600 !important;
  border-radius: 10px !important;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.btn-secondary {
  padding: 0 24px !important;
  height: 48px !important;
  font-size: 15px !important;
  font-weight: 600 !important;
  border-radius: 10px !important;
}

.actions-secondary {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: center;
}

/* ── Share ── */
.share-section {
  width: 100%;
  max-width: 480px;
  text-align: center;
}

.share-divider {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
}

.share-divider::before,
.share-divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--border);
}

.share-divider span {
  font-size: 12px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.share-row {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  flex-wrap: wrap;
}

.btn-copy {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 20px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 8px;
  color: var(--text-secondary);
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.btn-copy:hover {
  border-color: var(--primary);
  color: var(--primary);
}

.btn-copy.copied {
  border-color: var(--primary);
  color: var(--primary);
}

/* ── Animations ── */
.scale-in-enter-active {
  animation: scaleIn 0.6s cubic-bezier(0.22, 1, 0.36, 1);
}

@keyframes scaleIn {
  from { opacity: 0; transform: scale(0.9); }
  to { opacity: 1; transform: scale(1); }
}

.slide-up-enter-active {
  animation: slideUp 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}

@keyframes slideUp {
  from { opacity: 0; transform: translateY(30px); }
  to { opacity: 1; transform: translateY(0); }
}

/* ── Responsive ── */
@media (max-width: 640px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
  .complete-title {
    font-size: 28px;
  }
  .actions-secondary {
    flex-direction: column;
    width: 100%;
  }
  .btn-secondary {
    width: 100%;
  }
}
</style>
