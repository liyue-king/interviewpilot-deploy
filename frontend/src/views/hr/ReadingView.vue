<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getHrIntro, completeHrReading } from '@/api'

const router = useRouter()
const route = useRoute()
const sessionId = computed(() => route.params.id)

const READING_SECONDS = 300 // 5 分钟

const intro = ref(null) // { company_name, company_intro, key_points }
const loading = ref(true)
const remain = ref(READING_SECONDS)
const paused = ref(false)
const starting = ref(false)
let timerId = null

const formattedTime = computed(() => {
  const m = String(Math.floor(remain.value / 60)).padStart(2, '0')
  const s = String(remain.value % 60).padStart(2, '0')
  return `${m}:${s}`
})
const progress = computed(() =>
  Math.round(((READING_SECONDS - remain.value) / READING_SECONDS) * 100)
)
const timeUp = computed(() => remain.value <= 0)

function startTimer() {
  stopTimer()
  timerId = setInterval(() => {
    if (!paused.value && remain.value > 0) {
      remain.value--
      if (remain.value === 0) {
        stopTimer()
        ElMessage.info('阅读时间到，可以开始面试了')
      }
    }
  }, 1000)
}
function stopTimer() {
  if (timerId) clearInterval(timerId)
  timerId = null
}
function togglePause() {
  paused.value = !paused.value
}

async function loadIntro() {
  // 优先用路由 state 携带的数据，避免重复请求
  const passed = window.history.state?.intro
  if (passed) {
    intro.value = passed
    loading.value = false
    startTimer()
    return
  }
  try {
    const res = await getHrIntro(sessionId.value)
    if (res.data) {
      intro.value = res.data
    } else {
      ElMessage.error('公司介绍不存在或已过期')
      router.push('/hr/config')
    }
  } catch (e) {
    router.push('/hr/config')
  } finally {
    loading.value = false
    startTimer()
  }
}

async function handleStartInterview() {
  starting.value = true
  try {
    await completeHrReading(sessionId.value)
    router.push({ name: 'HrInterview', params: { id: sessionId.value } })
  } catch (e) {
    // 拦截器已提示
  } finally {
    starting.value = false
  }
}

onMounted(loadIntro)
onUnmounted(stopTimer)
</script>

<template>
  <div class="reading-page">
    <header class="top-bar">
      <div class="brand" @click="router.push('/dashboard')">
        <span class="material-symbols-outlined filled">bolt</span>
        <span class="brand-name">InterviewPilot</span>
      </div>
      <button class="btn-back" @click="router.push('/hr/config')">
        <span class="material-symbols-outlined">arrow_back</span>
        重新配置
      </button>
    </header>

    <main v-loading="loading" class="page-main">
      <div v-if="intro" class="content">
        <!-- 倒计时条 -->
        <section class="countdown-card" :class="{ 'time-up': timeUp }">
          <div class="cd-left">
            <span class="material-symbols-outlined cd-icon">timer</span>
            <div class="cd-info">
              <div class="cd-label">阅读倒计时</div>
              <div class="cd-time">{{ formattedTime }}</div>
            </div>
          </div>
          <div class="cd-right">
            <div class="cd-progress">
              <div class="cd-progress-bar" :style="{ width: progress + '%' }"></div>
            </div>
            <button class="cd-pause" @click="togglePause">
              <span class="material-symbols-outlined">{{ paused ? 'play_arrow' : 'pause' }}</span>
              {{ paused ? '继续' : '暂停' }}
            </button>
          </div>
        </section>

        <!-- 公司介绍 -->
        <section class="card intro-card">
          <div class="intro-header">
            <span class="material-symbols-outlined intro-icon">apartment</span>
            <h2 class="company-name">{{ intro.company_name }}</h2>
          </div>

          <div v-if="intro.key_points && intro.key_points.length" class="key-points">
            <div v-for="(kp, i) in intro.key_points" :key="i" class="kp-item">
              <span class="material-symbols-outlined kp-bullet">stars</span>
              <span>{{ kp }}</span>
            </div>
          </div>

          <div class="intro-text">{{ intro.company_intro }}</div>
        </section>

        <!-- 开始面试 -->
        <section class="action-section">
          <p class="action-tip">
            <span class="material-symbols-outlined">lightbulb</span>
            阅读完毕后点击下方按钮开始 HR 五维度问答面试
          </p>
          <button
            class="btn btn-primary start-btn"
            :disabled="starting"
            @click="handleStartInterview"
          >
            <span class="material-symbols-outlined">{{ starting ? 'hourglass_top' : 'play_circle' }}</span>
            {{ starting ? '正在进入面试...' : (timeUp ? '开始面试' : '我已阅读完毕，开始面试') }}
          </button>
        </section>
      </div>
    </main>
  </div>
</template>

<style scoped>
.reading-page {
  min-height: 100vh;
  background: var(--bg-base);
}
.top-bar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 56px;
  z-index: 50;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: rgba(11, 15, 23, 0.7);
  backdrop-filter: blur(20px) saturate(180%);
  border-bottom: 1px solid var(--border);
}
.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: var(--primary-light);
}
.brand-name {
  font-weight: 700;
  color: var(--text-primary);
}
.btn-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: transparent;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 13px;
  cursor: pointer;
  transition: var(--transition);
}
.btn-back:hover {
  color: var(--text-primary);
  border-color: var(--border-strong);
}

.page-main {
  max-width: 800px;
  margin: 0 auto;
  padding: 80px 24px 48px;
}
.content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 倒计时 */
.countdown-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 22px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  position: sticky;
  top: 72px;
  z-index: 10;
}
.countdown-card.time-up {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.15);
}
.cd-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.cd-icon {
  font-size: 32px;
  color: var(--primary-light);
}
.countdown-card.time-up .cd-icon {
  color: var(--accent);
}
.cd-label {
  font-size: 12px;
  color: var(--text-muted);
}
.cd-time {
  font-size: 28px;
  font-weight: 800;
  font-family: var(--font-mono);
  color: var(--text-primary);
  line-height: 1.1;
}
.cd-right {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 1;
  max-width: 280px;
}
.cd-progress {
  flex: 1;
  height: 6px;
  background: var(--bg-deep);
  border-radius: 3px;
  overflow: hidden;
}
.cd-progress-bar {
  height: 100%;
  background: var(--gradient-primary);
  transition: width 1s linear;
}
.cd-pause {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 32px;
  padding: 0 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: transparent;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
  white-space: nowrap;
}
.cd-pause:hover {
  color: var(--primary-light);
  border-color: var(--primary);
}
.cd-pause .material-symbols-outlined {
  font-size: 16px;
}

/* 公司介绍 */
.card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 28px;
}
.intro-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--border);
}
.intro-icon {
  font-size: 28px;
  color: var(--primary-light);
}
.company-name {
  font-size: 22px;
  font-weight: 800;
  color: var(--text-primary);
  margin: 0;
}
.key-points {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 22px;
  padding: 16px 18px;
  background: var(--primary-soft);
  border: 1px solid var(--border-primary);
  border-radius: var(--radius-md);
}
.kp-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.6;
}
.kp-bullet {
  font-size: 18px;
  color: var(--primary-light);
  flex-shrink: 0;
  margin-top: 1px;
}
.intro-text {
  font-size: 15px;
  line-height: 1.9;
  color: var(--text-secondary);
  white-space: pre-wrap;
}

/* 开始面试 */
.action-section {
  text-align: center;
  padding: 8px 0 16px;
}
.action-tip {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-muted);
  margin-bottom: 16px;
}
.action-tip .material-symbols-outlined {
  font-size: 18px;
  color: var(--warning);
}
.start-btn {
  min-width: 280px;
  height: 50px;
  font-size: 16px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.start-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

@media (max-width: 640px) {
  .countdown-card {
    flex-direction: column;
    align-items: stretch;
    gap: 12px;
  }
  .cd-right {
    max-width: none;
  }
  .start-btn {
    width: 100%;
  }
}
</style>
