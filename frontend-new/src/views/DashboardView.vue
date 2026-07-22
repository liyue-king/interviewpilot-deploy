<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import AppNav from '@/components/layout/AppNav.vue'
import AppFooter from '@/components/layout/AppFooter.vue'
import { useUserStore } from '@/stores/user'
import { getAbilityRadar, getHistoryList, updateProfile, uploadAvatar, changePasswordSimple } from '@/api'

const router = useRouter()
const userStore = useUserStore()

// 问候语（根据小时数计算）
const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 12) return '早上好'
  if (h < 18) return '下午好'
  return '晚上好'
})

// 在练技能数（雷达维度数量）
const skillCount = ref(0)

// 指标卡片
const metrics = computed(() => [
  {
    key: 'interviewCount',
    label: '累计面试',
    value: userStore.interviewCount,
    icon: 'work_history',
    color: 'linear-gradient(135deg, #6366F1, #8B5CF6)',
  },
  {
    key: 'avgScore',
    label: '平均得分',
    value: userStore.avgScore,
    icon: 'analytics',
    color: 'linear-gradient(135deg, #10B981, #34D399)',
  },
  {
    key: 'highestScore',
    label: '最高得分',
    value: userStore.highestScore,
    icon: 'military_tech',
    color: 'linear-gradient(135deg, #F59E0B, #EF4444)',
  },
  {
    key: 'skills',
    label: '在练技能',
    value: skillCount.value,
    icon: 'target',
    color: 'linear-gradient(135deg, #3B82F6, #6366F1)',
  },
])

// 雷达图
const radarRef = ref(null)
let chartInstance = null

function renderRadar(dimensions, scores) {
  if (!radarRef.value) return
  if (!chartInstance) {
    chartInstance = echarts.init(radarRef.value)
  }
  const max = Math.max(100, ...(scores || []).map(s => Number(s) || 0))
  chartInstance.setOption({
    tooltip: { trigger: 'item' },
    radar: {
      indicator: (dimensions || []).map(name => ({ name, max: 100 })),
      radius: '65%',
      splitNumber: 4,
      axisName: {
        color: '#9CA3AF',
        fontSize: 12,
      },
      splitLine: {
        lineStyle: { color: 'rgba(255,255,255,0.08)' },
      },
      splitArea: {
        areaStyle: {
          color: ['rgba(99,102,241,0.03)', 'rgba(99,102,241,0.06)'],
        },
      },
      axisLine: {
        lineStyle: { color: 'rgba(255,255,255,0.08)' },
      },
    },
    series: [
      {
        type: 'radar',
        data: [
          {
            value: scores || [],
            name: '能力分布',
            symbol: 'circle',
            symbolSize: 6,
            itemStyle: { color: '#6366F1' },
            lineStyle: { color: '#6366F1', width: 2 },
            areaStyle: {
              color: new echarts.graphic.RadialGradient(0.5, 0.5, 1, [
                { offset: 0, color: 'rgba(129,140,248,0.45)' },
                { offset: 1, color: 'rgba(99,102,241,0.05)' },
              ]),
            },
          },
        ],
      },
    ],
  })
  chartInstance.resize()
}

function handleResize() {
  chartInstance && chartInstance.resize()
}

// 最近训练列表
const recentList = ref([])
const listLoading = ref(false)

const difficultyMeta = {
  easy: { text: '初级', cls: 'easy' },
  junior: { text: '初级', cls: 'easy' },
  medium: { text: '中级', cls: 'medium' },
  mid: { text: '中级', cls: 'medium' },
  senior: { text: '高级', cls: 'hard' },
  hard: { text: '高级', cls: 'hard' },
  high: { text: '高级', cls: 'hard' },
}

function difficultyOf(d) {
  const key = String(d || '').toLowerCase()
  return difficultyMeta[key] || { text: d || '—', cls: 'medium' }
}

function formatDate(d) {
  if (!d) return '—'
  const date = new Date(d)
  if (isNaN(date.getTime())) return String(d)
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${m}-${day}`
}

function scoreColor(score) {
  const n = Number(score)
  if (isNaN(n)) return 'var(--text-secondary)'
  if (n >= 85) return 'var(--accent)'
  if (n >= 70) return 'var(--primary-light)'
  if (n >= 60) return 'var(--warning)'
  return 'var(--danger)'
}

async function loadRadar() {
  try {
    const res = await getAbilityRadar()
    const data = res.data || {}
    const dims = data.dimensions || []
    const scores = data.scores || []
    skillCount.value = dims.length
    await nextTick()
    renderRadar(dims, scores)
  } catch (e) {
    // 静默失败，拦截器已提示
  }
}

async function loadRecent() {
  listLoading.value = true
  try {
    const res = await getHistoryList({ page: 1, size: 5 })
    const data = res.data
    const list = Array.isArray(data) ? data : data?.list || data?.items || data?.records || []
    recentList.value = list
  } catch (e) {
    recentList.value = []
  } finally {
    listLoading.value = false
  }
}

function goConfig() {
  router.push('/interview/config')
}
function goHistory() {
  router.push('/history')
}
function goProfile() {
  profileForm.username = userStore.username
  profileVisible.value = true
}
function goPassword() {
  pwdForm.old_password = ''
  pwdForm.new_password = ''
  pwdForm.confirm_password = ''
  pwdVisible.value = true
}
function goReport(id) {
  if (id) router.push(`/report/${id}`)
}

// ── 编辑资料对话框 ──
const profileVisible = ref(false)
const profileForm = ref({ username: '' })
const profileLoading = ref(false)
const avatarFileRef = ref(null)

function triggerAvatarUpload() {
  avatarFileRef.value?.click()
}

async function handleAvatarChange(e) {
  const file = e.target.files?.[0]
  if (!file) return
  if (file.size > 5 * 1024 * 1024) {
    ElMessage.error('图片大小不能超过 5MB')
    return
  }
  profileLoading.value = true
  try {
    const res = await uploadAvatar(file)
    userStore.patchUser({ avatar: res.data.avatar })
    ElMessage.success('头像更新成功')
  } catch {
    // 拦截器已提示
  } finally {
    profileLoading.value = false
    e.target.value = ''
  }
}

async function handleSaveProfile() {
  if (!profileForm.value.username || profileForm.value.username === userStore.username) {
    profileVisible.value = false
    return
  }
  profileLoading.value = true
  try {
    const res = await updateProfile({ username: profileForm.value.username })
    userStore.patchUser({ username: res.data.username })
    ElMessage.success('资料更新成功')
    profileVisible.value = false
  } catch {
    // 拦截器已提示
  } finally {
    profileLoading.value = false
  }
}

// ── 修改密码对话框 ──
const pwdVisible = ref(false)
const pwdForm = ref({ old_password: '', new_password: '', confirm_password: '' })
const pwdLoading = ref(false)

async function handleChangePassword() {
  const f = pwdForm.value
  if (!f.old_password || !f.new_password || !f.confirm_password) {
    ElMessage.warning('请填写完整')
    return
  }
  if (f.new_password !== f.confirm_password) {
    ElMessage.error('两次输入的新密码不一致')
    return
  }
  pwdLoading.value = true
  try {
    await changePasswordSimple({
      old_password: f.old_password,
      new_password: f.new_password,
      confirm_password: f.confirm_password,
    })
    ElMessage.success('密码修改成功')
    pwdVisible.value = false
  } catch {
    // 拦截器已提示
  } finally {
    pwdLoading.value = false
  }
}

onMounted(async () => {
  if (!userStore.username) {
    await userStore.fetchUserInfo()
  }
  await nextTick()
  loadRadar()
  loadRecent()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
})
</script>

<template>
  <div class="dashboard-page">
    <AppNav />

    <main class="page-main">
      <div class="container">
        <!-- Hero 欢迎区 -->
        <section class="hero-section fade-in-up">
          <div class="hero-left">
            <div class="hero-greeting">
              <span class="material-symbols-outlined filled">waving_hand</span>
              {{ greeting }}，
            </div>
            <h1 class="hero-name gradient-text">{{ userStore.username || '开发者' }}</h1>
            <p class="hero-sub">
              欢迎回到 InterviewPilot 控制台，继续保持训练节奏，向 offer 稳步前进。
            </p>
            <div class="hero-actions">
              <button class="btn btn-primary" @click="goConfig">
                <span class="material-symbols-outlined">play_circle</span>
                开始面试
              </button>
              <button class="btn btn-ghost" @click="goHistory">
                <span class="material-symbols-outlined">history</span>
                查看历史
              </button>
            </div>
          </div>

          <div class="hero-right">
            <div v-for="m in metrics" :key="m.key" class="metric-card">
              <div class="metric-icon" :style="{ background: m.color }">
                <span class="material-symbols-outlined filled">{{ m.icon }}</span>
              </div>
              <div class="metric-info">
                <div class="metric-value">{{ m.value }}</div>
                <div class="metric-label">{{ m.label }}</div>
              </div>
            </div>
          </div>
        </section>

        <!-- 主体两栏 -->
        <section class="content-grid fade-in-up stagger-2">
          <!-- 左：用户资料卡片 -->
          <aside class="profile-card">
            <div class="profile-avatar" @click="triggerAvatarUpload" :title="'点击更换头像'">
              <img v-if="userStore.avatar" :src="userStore.avatar" alt="avatar" />
              <span v-else>{{ (userStore.username || 'U').charAt(0).toUpperCase() }}</span>
              <div class="avatar-overlay">
                <span class="material-symbols-outlined">photo_camera</span>
              </div>
            </div>
            <input ref="avatarFileRef" type="file" accept="image/jpeg,image/png,image/gif,image/webp" style="display:none" @change="handleAvatarChange" />
            <div class="profile-name">{{ userStore.username || '未登录' }}</div>
            <div class="profile-email">
              <span class="material-symbols-outlined">mail</span>
              {{ userStore.email || '未绑定邮箱' }}
            </div>
            <div class="profile-stats">
              <div class="profile-stat">
                <div class="ps-value">{{ userStore.interviewCount }}</div>
                <div class="ps-label">面试次数</div>
              </div>
              <div class="profile-divider"></div>
              <div class="profile-stat">
                <div class="ps-value">{{ userStore.avgScore }}</div>
                <div class="ps-label">平均分</div>
              </div>
            </div>
            <div class="profile-actions">
              <button class="btn btn-ghost profile-btn" @click="goProfile">
                <span class="material-symbols-outlined">edit</span>
                编辑资料
              </button>
              <button class="btn btn-ghost profile-btn" @click="goPassword">
                <span class="material-symbols-outlined">lock</span>
                修改密码
              </button>
            </div>
          </aside>

          <!-- 右：雷达图 + 最近训练 -->
          <div class="right-panels">
            <div class="panel-card">
              <div class="panel-header">
                <div class="panel-title">
                  <span class="material-symbols-outlined">radar</span>
                  能力雷达图
                </div>
                <span class="panel-tag">{{ skillCount }} 项维度</span>
              </div>
              <div ref="radarRef" class="radar-chart"></div>
            </div>

            <div class="panel-card">
              <div class="panel-header">
                <div class="panel-title">
                  <span class="material-symbols-outlined">history_edu</span>
                  最近训练
                </div>
                <button class="panel-more" @click="goHistory">
                  查看全部
                  <span class="material-symbols-outlined">arrow_forward</span>
                </button>
              </div>
              <div class="recent-list" v-loading="listLoading">
                <div v-if="!listLoading && recentList.length === 0" class="empty-state">
                  <span class="material-symbols-outlined">inbox</span>
                  <p>暂无训练记录，开始你的第一次面试吧</p>
                </div>
                <div
                  v-for="(item, idx) in recentList"
                  :key="idx"
                  class="recent-item"
                  @click="goReport(item.id || item.interview_id)"
                >
                  <div class="recent-position">
                    <span class="material-symbols-outlined">badge</span>
                    {{ item.position || item.role || '未知岗位' }}
                  </div>
                  <span class="recent-diff" :class="difficultyOf(item.difficulty).cls">
                    {{ difficultyOf(item.difficulty).text }}
                  </span>
                  <span class="recent-score" :style="{ color: scoreColor(item.score) }">
                    {{ item.score ?? '--' }}
                  </span>
                  <span class="recent-date">{{ formatDate(item.date || item.created_at || item.created_time) }}</span>
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>

    <AppFooter />

    <!-- 编辑资料对话框 -->
    <el-dialog v-model="profileVisible" title="编辑资料" width="420px" :close-on-click-modal="false">
      <div class="dialog-avatar-section">
        <div class="dialog-avatar" @click="triggerAvatarUpload">
          <img v-if="userStore.avatar" :src="userStore.avatar" alt="avatar" />
          <span v-else>{{ (userStore.username || 'U').charAt(0).toUpperCase() }}</span>
          <div class="avatar-overlay">
            <span class="material-symbols-outlined">photo_camera</span>
          </div>
        </div>
        <p class="dialog-avatar-tip">点击头像更换</p>
      </div>
      <el-form label-position="top" class="dialog-form">
        <el-form-item label="用户名">
          <el-input v-model="profileForm.username" placeholder="请输入用户名" size="large" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input :model-value="userStore.email" disabled size="large" />
        </el-form-item>
      </el-form>
      <template #footer>
        <button class="btn btn-ghost" @click="profileVisible = false">取消</button>
        <button class="btn btn-primary" :disabled="profileLoading" @click="handleSaveProfile">
          {{ profileLoading ? '保存中...' : '保存' }}
        </button>
      </template>
    </el-dialog>

    <!-- 修改密码对话框 -->
    <el-dialog v-model="pwdVisible" title="修改密码" width="420px" :close-on-click-modal="false">
      <el-form label-position="top" class="dialog-form">
        <el-form-item label="旧密码">
          <el-input v-model="pwdForm.old_password" type="password" show-password placeholder="请输入旧密码" size="large" />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="pwdForm.new_password" type="password" show-password placeholder="8-20位，含大小写字母和数字" size="large" />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="pwdForm.confirm_password" type="password" show-password placeholder="请再次输入新密码" size="large" @keyup.enter="handleChangePassword" />
        </el-form-item>
      </el-form>
      <template #footer>
        <button class="btn btn-ghost" @click="pwdVisible = false">取消</button>
        <button class="btn btn-primary" :disabled="pwdLoading" @click="handleChangePassword">
          {{ pwdLoading ? '修改中...' : '确认修改' }}
        </button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.dashboard-page {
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

/* ── Hero ── */
.hero-section {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 32px;
  align-items: center;
  margin-bottom: 40px;
}

.hero-left {
  padding: 8px 0;
}
.hero-greeting {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
  color: var(--text-secondary);
  font-weight: 500;
}
.hero-greeting .material-symbols-outlined {
  font-size: 22px;
  color: var(--primary-light);
}
.hero-name {
  font-size: 44px;
  font-weight: 800;
  line-height: 1.1;
  margin: 8px 0 14px;
  letter-spacing: -0.02em;
}
.hero-sub {
  font-size: 15px;
  color: var(--text-secondary);
  line-height: 1.7;
  max-width: 480px;
  margin-bottom: 28px;
}
.hero-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
.hero-actions .btn {
  padding: 12px 22px;
  font-size: 15px;
}

.hero-right {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
}
.metric-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 18px;
  display: flex;
  align-items: center;
  gap: 14px;
  transition: var(--transition);
}
.metric-card:hover {
  border-color: var(--border-strong);
  transform: translateY(-2px);
  box-shadow: var(--shadow-card);
}
.metric-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  flex-shrink: 0;
}
.metric-icon .material-symbols-outlined {
  font-size: 24px;
}
.metric-info {
  min-width: 0;
}
.metric-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
  font-family: var(--font-mono);
}
.metric-label {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
}

/* ── 主体两栏 ── */
.content-grid {
  display: grid;
  grid-template-columns: 1fr 1.6fr;
  gap: 24px;
  align-items: start;
}

/* 资料卡片 */
.profile-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 32px 24px;
  text-align: center;
  transition: var(--transition);
  position: sticky;
  top: 88px;
}
.profile-card:hover {
  border-color: var(--border-strong);
  transform: translateY(-2px);
  box-shadow: var(--shadow-card);
}
.profile-avatar {
  width: 84px;
  height: 84px;
  border-radius: 50%;
  background: var(--gradient-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 36px;
  font-weight: 700;
  color: #fff;
  margin: 0 auto 16px;
  box-shadow: 0 8px 24px var(--primary-glow);
  position: relative;
  cursor: pointer;
  overflow: hidden;
  transition: var(--transition);
}
.profile-avatar:hover {
  transform: scale(1.05);
}
.profile-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 50%;
}
.avatar-overlay {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.2s;
  border-radius: 50%;
}
.profile-avatar:hover .avatar-overlay,
.dialog-avatar:hover .avatar-overlay {
  opacity: 1;
}
.avatar-overlay .material-symbols-outlined {
  font-size: 24px;
  color: #fff;
}

/* ── 对话框样式 ── */
.dialog-avatar-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 24px;
}
.dialog-avatar {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: var(--gradient-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32px;
  font-weight: 700;
  color: #fff;
  position: relative;
  cursor: pointer;
  overflow: hidden;
}
.dialog-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 50%;
}
.dialog-avatar-tip {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 8px;
}
.dialog-form {
  margin-top: 8px;
}
:deep(.dialog-form .el-form-item__label) {
  color: var(--text-secondary) !important;
  font-size: 13px;
  font-weight: 600;
}

.profile-name {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
}
.profile-email {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-muted);
  margin-top: 6px;
  word-break: break-all;
}
.profile-email .material-symbols-outlined {
  font-size: 16px;
}
.profile-stats {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 20px;
  margin: 24px 0;
  padding: 16px 0;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}
.profile-stat {
  flex: 1;
}
.ps-value {
  font-size: 22px;
  font-weight: 700;
  color: var(--primary-light);
  font-family: var(--font-mono);
}
.ps-label {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 4px;
}
.profile-divider {
  width: 1px;
  height: 32px;
  background: var(--border);
}
.profile-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.profile-btn {
  width: 100%;
  justify-content: center;
}

/* 右侧面板 */
.right-panels {
  display: flex;
  flex-direction: column;
  gap: 24px;
}
.panel-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
  transition: var(--transition);
}
.panel-card:hover {
  border-color: var(--border-strong);
  transform: translateY(-2px);
  box-shadow: var(--shadow-card);
}
.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
}
.panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}
.panel-title .material-symbols-outlined {
  font-size: 20px;
  color: var(--primary-light);
}
.panel-tag {
  font-size: 12px;
  color: var(--primary-light);
  background: var(--primary-soft);
  border: 1px solid var(--border-primary);
  padding: 4px 10px;
  border-radius: var(--radius-full);
}
.panel-more {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 13px;
  cursor: pointer;
  font-family: inherit;
  transition: var(--transition);
}
.panel-more:hover {
  color: var(--primary-light);
}
.panel-more .material-symbols-outlined {
  font-size: 16px;
}

.radar-chart {
  width: 100%;
  height: 320px;
}

/* 最近训练列表 */
.recent-list {
  display: flex;
  flex-direction: column;
}
.recent-item {
  display: grid;
  grid-template-columns: 1.6fr 0.8fr 0.6fr 1fr;
  align-items: center;
  gap: 12px;
  padding: 14px 12px;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: var(--transition);
  border: 1px solid transparent;
}
.recent-item:hover {
  background: var(--bg-hover);
  border-color: var(--border);
}
.recent-item + .recent-item {
  border-top: 1px solid var(--border);
  border-top-left-radius: 0;
  border-top-right-radius: 0;
}
.recent-item:hover + .recent-item {
  border-top-color: transparent;
}
.recent-position {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
  min-width: 0;
}
.recent-position .material-symbols-outlined {
  font-size: 18px;
  color: var(--primary-light);
}
.recent-diff {
  justify-self: start;
  font-size: 12px;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: var(--radius-full);
  border: 1px solid var(--border);
}
.recent-diff.easy {
  color: var(--accent);
  background: rgba(16, 185, 129, 0.12);
  border-color: rgba(16, 185, 129, 0.3);
}
.recent-diff.medium {
  color: var(--primary-light);
  background: var(--primary-soft);
  border-color: var(--border-primary);
}
.recent-diff.hard {
  color: var(--danger);
  background: rgba(239, 68, 68, 0.12);
  border-color: rgba(239, 68, 68, 0.3);
}
.recent-score {
  font-size: 16px;
  font-weight: 700;
  font-family: var(--font-mono);
  justify-self: center;
}
.recent-date {
  font-size: 13px;
  color: var(--text-muted);
  font-family: var(--font-mono);
  justify-self: end;
  text-align: right;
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

/* ── 响应式 ── */
@media (max-width: 980px) {
  .hero-section {
    grid-template-columns: 1fr;
  }
  .content-grid {
    grid-template-columns: 1fr;
  }
  .profile-card {
    position: static;
  }
}
@media (max-width: 640px) {
  .hero-name {
    font-size: 32px;
  }
  .hero-right {
    grid-template-columns: 1fr;
  }
  .recent-item {
    grid-template-columns: 1fr 0.6fr;
    row-gap: 6px;
  }
  .recent-score,
  .recent-date {
    justify-self: start;
  }
}
</style>
