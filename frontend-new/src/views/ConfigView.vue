<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppNav from '@/components/layout/AppNav.vue'
import AppFooter from '@/components/layout/AppFooter.vue'
import { useUserStore } from '@/stores/user'
import { getInterviewerProfiles, startInterview } from '@/api'

const router = useRouter()
const userStore = useUserStore()

// 统计卡片
const stats = computed(() => [
  {
    label: '累计面试',
    value: userStore.interviewCount,
    icon: 'work_history',
    color: 'linear-gradient(135deg, #6366F1, #8B5CF6)',
  },
  {
    label: '平均得分',
    value: userStore.avgScore,
    icon: 'analytics',
    color: 'linear-gradient(135deg, #10B981, #34D399)',
  },
  {
    label: '最高得分',
    value: userStore.highestScore,
    icon: 'military_tech',
    color: 'linear-gradient(135deg, #F59E0B, #EF4444)',
  },
  {
    label: '学习时长',
    value: '17h',
    icon: 'schedule',
    color: 'linear-gradient(135deg, #3B82F6, #6366F1)',
  },
])

// 岗位选择 — key 必须与数据库 interview_questions.category 一致
const positions = [
  { key: 'Java后端', label: 'Java', icon: 'coffee', desc: '后端开发主流栈' },
  { key: 'Python后端', label: 'Python', icon: 'data_line', desc: '全栈与数据方向' },
  { key: '前端', label: '前端开发', icon: 'monitor', desc: 'Web 与跨端开发' },
]
const activePosition = ref('Java后端')

// 难度选择 — key 必须与数据库 interview_questions.difficulty 一致
const difficulties = [
  { key: '初级', label: '初级' },
  { key: '中级', label: '中级' },
  { key: '高级', label: '高级' },
]
const activeDifficulty = ref('中级')

// 面试官列表
const interviewers = ref([])
const interviewerLoading = ref(false)
const activeInterviewer = ref(null)

async function loadInterviewers() {
  interviewerLoading.value = true
  try {
    const res = await getInterviewerProfiles()
    const data = res.data
    const list = Array.isArray(data) ? data : data?.list || data?.items || data?.profiles || []
    interviewers.value = list
    if (list.length > 0) {
      activeInterviewer.value = list[0].type || list[0].id || list[0].key
    }
  } catch (e) {
    interviewers.value = []
  } finally {
    interviewerLoading.value = false
  }
}

function selectInterviewer(item) {
  activeInterviewer.value = item.type || item.id || item.key
}

function interviewerTags(item) {
  const tags = item.tags || item.tag || item.labels
  if (Array.isArray(tags)) return tags
  if (typeof tags === 'string' && tags) return tags.split(/[,，]/).filter(Boolean)
  return []
}

function interviewerAvatar(item) {
  const name = item.name || item.nickname || 'AI'
  return name.charAt(0).toUpperCase()
}

function interviewerName(item) {
  return item.name || item.nickname || item.title || '面试官'
}

function interviewerKey(item) {
  return item.type || item.id || item.key
}

function interviewerDesc(item) {
  return item.desc || item.description || item.style || ''
}

// 开始面试
const starting = ref(false)

async function handleStart() {
  if (!activePosition.value) {
    ElMessage.warning('请选择目标岗位')
    return
  }
  if (!activeDifficulty.value) {
    ElMessage.warning('请选择难度等级')
    return
  }
  starting.value = true
  try {
    const payload = {
      position: activePosition.value,
      difficulty: activeDifficulty.value,
      interviewer_type: activeInterviewer.value,
      voice_enabled: true,
    }
    const res = await startInterview(payload)
    const data = res.data || {}
    const interviewId = data.interview_id || data.id
    if (!interviewId) {
      ElMessage.error('未获取到面试 ID，请重试')
      return
    }
    ElMessage.success('面试已创建，正在进入面试间…')
    router.push(`/interview/${interviewId}`)
  } catch (e) {
    // 拦截器已提示
  } finally {
    starting.value = false
  }
}

onMounted(async () => {
  if (!userStore.username) {
    await userStore.fetchUserInfo()
  }
  loadInterviewers()
})
</script>

<template>
  <div class="config-page">
    <AppNav />

    <main class="page-main">
      <div class="container">
        <!-- 欢迎区 -->
        <section class="welcome-section fade-in-up">
          <div class="welcome-greeting">
            <span class="material-symbols-outlined filled">waving_hand</span>
            下午好，
          </div>
          <h1 class="welcome-name gradient-text">{{ userStore.username || '开发者' }}</h1>
          <p class="welcome-sub">今天适合进行一次面试练习</p>
        </section>

        <!-- 统计卡片 -->
        <section class="stats-row fade-in-up stagger-1">
          <div v-for="s in stats" :key="s.label" class="stat-card">
            <div class="stat-icon" :style="{ background: s.color }">
              <span class="material-symbols-outlined filled">{{ s.icon }}</span>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ s.value }}</div>
              <div class="stat-label">{{ s.label }}</div>
            </div>
          </div>
        </section>

        <!-- 配置区 -->
        <section class="config-grid fade-in-up stagger-2">
          <!-- 左侧：岗位 + 难度 -->
          <div class="config-left">
            <!-- 岗位选择 -->
            <div class="config-card">
              <div class="card-header">
                <div class="card-title">
                  <span class="material-symbols-outlined">badge</span>
                  选择岗位
                </div>
                <span class="card-hint">匹配对应岗位的题库与考察点</span>
              </div>
              <div class="position-grid">
                <button
                  v-for="p in positions"
                  :key="p.key"
                  class="position-btn"
                  :class="{ active: activePosition === p.key }"
                  @click="activePosition = p.key"
                >
                  <div class="position-icon">
                    <span class="material-symbols-outlined filled">{{ p.icon }}</span>
                  </div>
                  <div class="position-name">{{ p.label }}</div>
                  <div class="position-desc">{{ p.desc }}</div>
                  <span class="position-check">
                    <span class="material-symbols-outlined">check_circle</span>
                  </span>
                </button>
              </div>
            </div>

            <!-- 难度选择 -->
            <div class="config-card">
              <div class="card-header">
                <div class="card-title">
                  <span class="material-symbols-outlined">tune</span>
                  难度等级
                </div>
                <span class="card-hint">自适应你的当前水平</span>
              </div>
              <div class="difficulty-group">
                <button
                  v-for="d in difficulties"
                  :key="d.key"
                  class="difficulty-pill"
                  :class="{ active: activeDifficulty === d.key }"
                  @click="activeDifficulty = d.key"
                >
                  {{ d.label }}
                </button>
              </div>
              <div class="difficulty-desc">
                <span class="material-symbols-outlined">info</span>
                当前选择：<strong>{{ difficulties.find(d => d.key === activeDifficulty)?.label }}</strong>
                级别，将根据该难度调整题目深度与追问强度。
              </div>
            </div>
          </div>

          <!-- 右侧：面试官 + 开始按钮 -->
          <div class="config-right">
            <div class="config-card interviewer-card">
              <div class="card-header">
                <div class="card-title">
                  <span class="material-symbols-outlined">support_agent</span>
                  选择面试官
                </div>
                <span class="card-hint">不同风格的 AI 面试官</span>
              </div>
              <div class="interviewer-list" v-loading="interviewerLoading">
                <div
                  v-for="item in interviewers"
                  :key="interviewerKey(item)"
                  class="interviewer-item"
                  :class="{ active: activeInterviewer === interviewerKey(item) }"
                  @click="selectInterviewer(item)"
                >
                  <div class="interviewer-avatar">
                    {{ interviewerAvatar(item) }}
                  </div>
                  <div class="interviewer-info">
                    <div class="interviewer-name">{{ interviewerName(item) }}</div>
                    <div class="interviewer-desc" v-if="interviewerDesc(item)">
                      {{ interviewerDesc(item) }}
                    </div>
                    <div class="interviewer-tags" v-if="interviewerTags(item).length">
                      <span v-for="(t, i) in interviewerTags(item)" :key="i" class="tag">{{ t }}</span>
                    </div>
                  </div>
                  <span class="interviewer-check">
                    <span class="material-symbols-outlined filled">check_circle</span>
                  </span>
                </div>
                <div v-if="!interviewerLoading && interviewers.length === 0" class="empty-state">
                  <span class="material-symbols-outlined">person_off</span>
                  <p>暂无可选面试官</p>
                </div>
              </div>
            </div>

            <!-- 开始面试按钮 -->
            <button class="start-btn" :disabled="starting" @click="handleStart">
              <span v-if="starting" class="spinner-mini"></span>
              <span v-else class="material-symbols-outlined">rocket_launch</span>
              {{ starting ? '创建面试中…' : '开始面试' }}
            </button>
            <p class="start-tip">
              <span class="material-symbols-outlined">mic</span>
              将启用语音模式，请确保麦克风可用
            </p>
          </div>
        </section>
      </div>
    </main>

    <AppFooter />
  </div>
</template>

<style scoped>
.config-page {
  min-height: 100vh;
  background: var(--bg-base);
  display: flex;
  flex-direction: column;
}

.page-main {
  flex: 1;
  padding-top: 72px;
  padding-bottom: 64px;
}

/* ── 欢迎区 ── */
.welcome-section {
  margin-bottom: 32px;
}
.welcome-greeting {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
  color: var(--text-secondary);
  font-weight: 500;
}
.welcome-greeting .material-symbols-outlined {
  font-size: 22px;
  color: var(--primary-light);
}
.welcome-name {
  font-size: 40px;
  font-weight: 800;
  line-height: 1.1;
  margin: 6px 0 10px;
  letter-spacing: -0.02em;
}
.welcome-sub {
  font-size: 15px;
  color: var(--text-secondary);
}

/* ── 统计卡片 ── */
.stats-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 36px;
}
.stat-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 18px;
  display: flex;
  align-items: center;
  gap: 14px;
  transition: var(--transition);
}
.stat-card:hover {
  border-color: var(--border-strong);
  transform: translateY(-2px);
  box-shadow: var(--shadow-card);
}
.stat-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  flex-shrink: 0;
}
.stat-icon .material-symbols-outlined {
  font-size: 24px;
}
.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
  font-family: var(--font-mono);
}
.stat-label {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
}

/* ── 配置区两栏 ── */
.config-grid {
  display: grid;
  grid-template-columns: 1.8fr 1fr;
  gap: 24px;
  align-items: start;
}

.config-left {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.config-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
  transition: var(--transition);
}
.config-card:hover {
  border-color: var(--border-strong);
  transform: translateY(-2px);
  box-shadow: var(--shadow-card);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  gap: 12px;
  flex-wrap: wrap;
}
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}
.card-title .material-symbols-outlined {
  font-size: 20px;
  color: var(--primary-light);
}
.card-hint {
  font-size: 12px;
  color: var(--text-muted);
}

/* 岗位选择 */
.position-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}
.position-btn {
  position: relative;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 20px 16px;
  cursor: pointer;
  font-family: inherit;
  text-align: left;
  transition: var(--transition);
  overflow: hidden;
}
.position-btn:hover {
  border-color: var(--border-strong);
  background: var(--bg-hover);
  transform: translateY(-2px);
}
.position-btn.active {
  background: var(--gradient-primary);
  border-color: transparent;
  color: #fff;
  box-shadow: 0 8px 24px var(--primary-glow);
}
.position-icon {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-sm);
  background: var(--primary-soft);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--primary-light);
  margin-bottom: 12px;
  transition: var(--transition);
}
.position-btn.active .position-icon {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
}
.position-icon .material-symbols-outlined {
  font-size: 22px;
}
.position-name {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 4px;
}
.position-btn.active .position-name {
  color: #fff;
}
.position-desc {
  font-size: 12px;
  color: var(--text-muted);
}
.position-btn.active .position-desc {
  color: rgba(255, 255, 255, 0.85);
}
.position-check {
  position: absolute;
  top: 12px;
  right: 12px;
  opacity: 0;
  transition: var(--transition);
  color: #fff;
}
.position-btn.active .position-check {
  opacity: 1;
}
.position-check .material-symbols-outlined {
  font-size: 20px;
}

/* 难度选择 */
.difficulty-group {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.difficulty-pill {
  padding: 10px 24px;
  border-radius: var(--radius-full);
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
}
.difficulty-pill:hover {
  border-color: var(--border-strong);
  color: var(--text-primary);
  background: var(--bg-hover);
}
.difficulty-pill.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #fff;
  box-shadow: 0 4px 16px var(--primary-glow);
}
.difficulty-desc {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 16px;
  padding: 12px 14px;
  background: var(--bg-deep);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  font-size: 13px;
  color: var(--text-secondary);
}
.difficulty-desc .material-symbols-outlined {
  font-size: 18px;
  color: var(--primary-light);
  flex-shrink: 0;
}
.difficulty-desc strong {
  color: var(--primary-light);
  font-weight: 700;
  margin: 0 4px;
}

/* 面试官列表 */
.interviewer-card {
  position: sticky;
  top: 88px;
}
.interviewer-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.interviewer-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px 14px 18px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: var(--transition);
  overflow: hidden;
}
.interviewer-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
  background: var(--primary);
  opacity: 0;
  transition: var(--transition);
}
.interviewer-item:hover {
  border-color: var(--border-strong);
  background: var(--bg-hover);
}
.interviewer-item.active {
  background: var(--primary-soft);
  border-color: var(--border-primary);
}
.interviewer-item.active::before {
  opacity: 1;
}
.interviewer-avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--gradient-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  color: #fff;
  flex-shrink: 0;
  font-size: 18px;
}
.interviewer-info {
  flex: 1;
  min-width: 0;
}
.interviewer-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}
.interviewer-desc {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
  line-height: 1.5;
}
.interviewer-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}
.tag {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  background: var(--primary-soft);
  color: var(--primary-light);
  border: 1px solid var(--border-primary);
}
.interviewer-check {
  color: var(--primary);
  opacity: 0;
  transition: var(--transition);
  flex-shrink: 0;
}
.interviewer-item.active .interviewer-check {
  opacity: 1;
}
.interviewer-check .material-symbols-outlined {
  font-size: 22px;
}

.empty-state {
  text-align: center;
  padding: 40px 16px;
  color: var(--text-muted);
}
.empty-state .material-symbols-outlined {
  font-size: 40px;
  display: block;
  margin-bottom: 8px;
  opacity: 0.5;
}
.empty-state p {
  font-size: 13px;
}

/* 开始面试按钮 */
.start-btn {
  width: 100%;
  margin-top: 20px;
  padding: 16px 24px;
  border: none;
  border-radius: var(--radius-md);
  background: var(--gradient-primary);
  color: #fff;
  font-family: inherit;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  transition: var(--transition);
  box-shadow: 0 8px 24px var(--primary-glow);
}
.start-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 12px 32px var(--primary-glow);
}
.start-btn:active:not(:disabled) {
  transform: translateY(0) scale(0.99);
}
.start-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}
.start-btn .material-symbols-outlined {
  font-size: 22px;
}
.spinner-mini {
  width: 18px;
  height: 18px;
  border: 2px solid rgba(255, 255, 255, 0.4);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  display: inline-block;
}
.start-tip {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-top: 12px;
  font-size: 12px;
  color: var(--text-muted);
}
.start-tip .material-symbols-outlined {
  font-size: 16px;
}

/* ── 响应式 ── */
@media (max-width: 980px) {
  .config-grid {
    grid-template-columns: 1fr;
  }
  .interviewer-card {
    position: static;
  }
  .stats-row {
    grid-template-columns: repeat(2, 1fr);
  }
}
@media (max-width: 640px) {
  .welcome-name {
    font-size: 32px;
  }
  .stats-row {
    grid-template-columns: 1fr;
  }
  .position-grid {
    grid-template-columns: 1fr;
  }
}
</style>
