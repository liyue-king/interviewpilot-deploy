<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import AppNav from '@/components/layout/AppNav.vue'
import { useUserStore } from '@/stores/user'
import { getAbilityRadar, getHistoryList, updateProfile, uploadAvatar, changePasswordSimple } from '@/api'

const router = useRouter()
const userStore = useUserStore()

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 12) return '早上好'
  if (h < 18) return '下午好'
  return '晚上好'
})

// ── 数字动画计数器 ──
function useAnimatedNumber(target, duration = 800) {
  const val = ref(0)
  watch(() => target.value, (t) => {
    const targetNum = Number(t) || 0
    if (isNaN(targetNum)) { val.value = 0; return }
    const start = val.value
    const diff = targetNum - start
    if (Math.abs(diff) < 1) { val.value = targetNum; return }
    const steps = 30; let i = 0
    const step = () => {
      i++
      const progress = i / steps
      const eased = 1 - Math.pow(1 - progress, 3)
      val.value = Math.round(start + diff * eased)
      if (i < steps) requestAnimationFrame(step)
      else val.value = targetNum
    }
    requestAnimationFrame(step)
  }, { immediate: true })
  return val
}

const animAvg = useAnimatedNumber(computed(() => userStore.avgScore))
const animHigh = useAnimatedNumber(computed(() => userStore.highestScore))
const animCount = useAnimatedNumber(computed(() => userStore.interviewCount))
const skillCount = ref(0)

// ── 雷达图 ──
const radarRef = ref(null)
let chartInstance = null

function renderRadar(dimensions, scores) {
  if (!radarRef.value) return
  if (!chartInstance) chartInstance = echarts.init(radarRef.value)
  chartInstance.setOption({
    backgroundColor: 'transparent',
    tooltip: { trigger: 'item' },
    radar: {
      indicator: (dimensions || []).map(name => ({ name, max: 100 })),
      radius: '60%',
      splitNumber: 4,
      axisName: { color: '#9CA3AF', fontSize: 11 },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } },
      splitArea: { areaStyle: { color: ['transparent', 'rgba(99,102,241,0.04)'] } },
      axisLine: { lineStyle: { color: 'rgba(255,255,255,0.08)' } },
    },
    series: [{
      type: 'radar',
      data: [{
        value: scores || [],
        name: '你',
        symbol: 'circle', symbolSize: 5,
        itemStyle: { color: '#818CF8' },
        lineStyle: { color: '#6366F1', width: 2 },
        areaStyle: { color: 'rgba(99,102,241,0.18)' },
      }],
    }],
  })
}

function handleResize() { chartInstance && chartInstance.resize() }

// ── 最近记录 ──
const recentList = ref([])
const listLoading = ref(false)

const difficultyMeta = {
  easy: '初级', junior: '初级', medium: '中级', mid: '中级',
  senior: '高级', hard: '高级', high: '高级',
}
function diffText(d) { return difficultyMeta[String(d || '').toLowerCase()] || d || '—' }

function formatDate(d) {
  if (!d) return '—'
  const date = new Date(d)
  if (isNaN(date.getTime())) return String(d)
  return `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}-${String(date.getDate()).padStart(2,'0')}`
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
  } catch (e) {}
}

async function loadRecent() {
  listLoading.value = true
  try {
    const res = await getHistoryList({ page: 1, size: 5 })
    const data = res.data
    const list = Array.isArray(data) ? data : data?.list || data?.items || data?.records || []
    recentList.value = list
  } catch (e) { recentList.value = [] }
  finally { listLoading.value = false }
}

// ── 路由 ──
function goConfig() { router.push('/interview/config') }
function goResume() { router.push('/resume/upload') }
function goHr() { router.push('/hr/config') }
function goHistory() { router.push('/history') }
function goReport(id) { if (id) router.push(`/report/${id}`) }

// ── 资料 / 密码弹窗（保持原有逻辑） ──
const profileVisible = ref(false)
const profileForm = ref({ username: '' })
const profileLoading = ref(false)
const avatarFileRef = ref(null)

function triggerAvatarUpload() { avatarFileRef.value?.click() }
async function handleAvatarChange(e) {
  const file = e.target.files?.[0]
  if (!file) return
  if (file.size > 5 * 1024 * 1024) { ElMessage.error('图片大小不能超过 5MB'); return }
  profileLoading.value = true
  try {
    const res = await uploadAvatar(file)
    userStore.patchUser({ avatar: res.data.avatar })
    ElMessage.success('头像更新成功')
  } catch {} finally { profileLoading.value = false }
}
async function handleSaveProfile() {
  if (!profileForm.value.username) { ElMessage.warning('用户名不能为空'); return }
  profileLoading.value = true
  try {
    await updateProfile({ username: profileForm.value.username })
    userStore.patchUser({ username: profileForm.value.username })
    ElMessage.success('资料已更新')
    profileVisible.value = false
  } catch {} finally { profileLoading.value = false }
}

const pwdVisible = ref(false)
const pwdForm = ref({ old_password: '', new_password: '', confirm_password: '' })
const pwdLoading = ref(false)
async function handleChangePassword() {
  if (pwdForm.value.new_password !== pwdForm.value.confirm_password) { ElMessage.warning('两次输入的密码不一致'); return }
  pwdLoading.value = true
  try {
    await changePasswordSimple(pwdForm.value)
    ElMessage.success('密码已修改')
    pwdVisible.value = false
  } catch {} finally { pwdLoading.value = false }
}

onMounted(async () => {
  if (!userStore.username) await userStore.fetchUserInfo()
  await nextTick()
  loadRadar()
  loadRecent()
  window.addEventListener('resize', handleResize)
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  if (chartInstance) { chartInstance.dispose(); chartInstance = null }
})
</script>

<template>
  <div class="db-page">
    <AppNav />

    <main class="db-main">
      <!-- ─────────────── 顶部：欢迎 + 数据条 ─────────────── -->
      <div class="db-hero">
        <div class="db-greeting">
          <span class="greeting-wave">👋</span>
          <span class="greeting-text">{{ greeting }}，</span>
          <span class="greeting-name">{{ userStore.username || '开发者' }}</span>
        </div>
        <div class="db-stats">
          <div class="stat-item">
            <div class="stat-num">{{ animCount }}</div>
            <div class="stat-label">累计面试</div>
          </div>
          <div class="stat-divider"></div>
          <div class="stat-item">
            <div class="stat-num accent">{{ animAvg }}</div>
            <div class="stat-label">平均得分</div>
          </div>
          <div class="stat-divider"></div>
          <div class="stat-item">
            <div class="stat-num gold">{{ animHigh }}</div>
            <div class="stat-label">最高得分</div>
          </div>
        </div>
      </div>

      <!-- ─────────────── 中段：快速入口 + 最近训练 ─────────────── -->
      <div class="db-middle">
        <!-- 快速入口：三张大卡片 -->
        <div class="quick-actions">
          <button class="qa-card" @click="goConfig">
            <div class="qa-icon qa-play">
              <span class="material-symbols-outlined filled">play_circle</span>
            </div>
            <div class="qa-body">
              <div class="qa-title">开始面试</div>
              <div class="qa-desc">选择岗位与难度，AI 模拟真实面试流程</div>
            </div>
            <span class="material-symbols-outlined qa-arrow">arrow_forward</span>
          </button>
          <button class="qa-card" @click="goResume">
            <div class="qa-icon qa-resume">
              <span class="material-symbols-outlined filled">description</span>
            </div>
            <div class="qa-body">
              <div class="qa-title">简历面试</div>
              <div class="qa-desc">上传简历，AI 提取针对性题目精准考察</div>
            </div>
            <span class="material-symbols-outlined qa-arrow">arrow_forward</span>
          </button>
          <button class="qa-card" @click="goHr">
            <div class="qa-icon qa-hr">
              <span class="material-symbols-outlined filled">groups</span>
            </div>
            <div class="qa-body">
              <div class="qa-title">人事面试</div>
              <div class="qa-desc">阅读公司介绍，AI 模拟 HR 五维度问答</div>
            </div>
            <span class="material-symbols-outlined qa-arrow">arrow_forward</span>
          </button>
          <button class="qa-card" @click="goHistory">
            <div class="qa-icon qa-history">
              <span class="material-symbols-outlined filled">history</span>
            </div>
            <div class="qa-body">
              <div class="qa-title">训练记录</div>
              <div class="qa-desc">查看历史报告，追踪成长与薄弱环节</div>
            </div>
            <span class="material-symbols-outlined qa-arrow">arrow_forward</span>
          </button>
        </div>

        <!-- 最近训练 -->
        <div class="recent-panel">
          <div class="panel-head">
            <span class="panel-head-title">最近训练</span>
            <button class="panel-head-more" @click="goHistory">全部 <span class="material-symbols-outlined">arrow_forward</span></button>
          </div>
          <div class="recent-list" v-loading="listLoading">
            <div v-if="!listLoading && recentList.length === 0" class="recent-empty">
              <span class="material-symbols-outlined">inbox</span>
              <p>还没有训练记录</p>
            </div>
            <div
              v-for="(item, idx) in recentList" :key="idx"
              class="recent-row" @click="goReport(item.id || item.interview_id)"
            >
              <div class="rr-position">{{ item.position || '未知岗位' }}</div>
              <div class="rr-diff">{{ diffText(item.difficulty) }}</div>
              <div class="rr-score-bar">
                <div class="rr-score-fill" :style="{ width: (item.score || 0) + '%', background: scoreColor(item.score) }"></div>
              </div>
              <div class="rr-score" :style="{ color: scoreColor(item.score) }">{{ item.score ?? '--' }}</div>
              <div class="rr-date">{{ formatDate(item.date || item.created_at) }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- ─────────────── 底部：雷达图 + 个人信息卡 ─────────────── -->
      <div class="db-bottom">
        <div class="radar-card">
          <div class="panel-head">
            <span class="panel-head-title">能力雷达</span>
            <span class="panel-tag">{{ skillCount }} 维度</span>
          </div>
          <div ref="radarRef" class="radar-chart"></div>
        </div>

        <div class="profile-card">
          <div class="pro-avatar-wrap" @click="triggerAvatarUpload" title="点击更换头像">
            <img v-if="userStore.avatar" :src="userStore.avatar" alt="avatar" class="pro-avatar-img" />
            <span v-else class="pro-avatar-txt">{{ (userStore.username || 'U').charAt(0).toUpperCase() }}</span>
            <div class="pro-avatar-cam"><span class="material-symbols-outlined">photo_camera</span></div>
          </div>
          <input ref="avatarFileRef" type="file" accept="image/jpeg,image/png,image/gif,image/webp" style="display:none" @change="handleAvatarChange" />
          <div class="pro-name">{{ userStore.username || '未登录' }}</div>
          <div class="pro-email">{{ userStore.email || '未绑定邮箱' }}</div>
          <div class="pro-actions">
            <button class="pro-btn" @click="profileVisible = true; profileForm.username = userStore.username"><span class="material-symbols-outlined">edit</span>编辑资料</button>
            <button class="pro-btn" @click="pwdVisible = true; pwdForm.old_password='';pwdForm.new_password='';pwdForm.confirm_password=''"><span class="material-symbols-outlined">lock</span>修改密码</button>
          </div>
        </div>
      </div>
    </main>

    <!-- 弹窗：与原版相同 -->
    <el-dialog v-model="profileVisible" title="编辑资料" width="420px" :close-on-click-modal="false">
      <div class="dialog-avatar-section">
        <div class="dialog-avatar" @click="triggerAvatarUpload">
          <img v-if="userStore.avatar" :src="userStore.avatar" alt="avatar" />
          <span v-else>{{ (userStore.username || 'U').charAt(0).toUpperCase() }}</span>
          <div class="avatar-overlay"><span class="material-symbols-outlined">photo_camera</span></div>
        </div>
        <p class="dialog-avatar-tip">点击头像更换</p>
      </div>
      <el-form label-position="top" class="dialog-form">
        <el-form-item label="用户名"><el-input v-model="profileForm.username" placeholder="请输入用户名" size="large" /></el-form-item>
        <el-form-item label="邮箱"><el-input :model-value="userStore.email" disabled size="large" /></el-form-item>
      </el-form>
      <template #footer>
        <button class="btn btn-ghost" @click="profileVisible = false">取消</button>
        <button class="btn btn-primary" :disabled="profileLoading" @click="handleSaveProfile">{{ profileLoading ? '保存中...' : '保存' }}</button>
      </template>
    </el-dialog>

    <el-dialog v-model="pwdVisible" title="修改密码" width="420px" :close-on-click-modal="false">
      <el-form label-position="top" class="dialog-form">
        <el-form-item label="旧密码"><el-input v-model="pwdForm.old_password" type="password" show-password placeholder="请输入旧密码" size="large" /></el-form-item>
        <el-form-item label="新密码"><el-input v-model="pwdForm.new_password" type="password" show-password placeholder="8-20位，含大小写字母和数字" size="large" /></el-form-item>
        <el-form-item label="确认新密码"><el-input v-model="pwdForm.confirm_password" type="password" show-password @keyup.enter="handleChangePassword" placeholder="请再次输入新密码" size="large" /></el-form-item>
      </el-form>
      <template #footer>
        <button class="btn btn-ghost" @click="pwdVisible = false">取消</button>
        <button class="btn btn-primary" :disabled="pwdLoading" @click="handleChangePassword">{{ pwdLoading ? '修改中...' : '确认修改' }}</button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.db-page { min-height: 100vh; background: var(--bg-base); position: relative; overflow-x: hidden; }
.db-page::before {
  content: ''; position: fixed; inset: 0; z-index: 0;
  background: radial-gradient(ellipse 80% 60% at 50% 0%, rgba(99,102,241,0.12), transparent 60%),
              radial-gradient(ellipse 60% 50% at 80% 100%, rgba(16,185,129,0.06), transparent 60%);
  pointer-events: none;
}
.db-main { position: relative; z-index: 1; max-width: 1080px; margin: 0 auto; padding: 88px 24px 48px; }

/* ── Hero ── */
.db-hero { display: flex; align-items: flex-end; justify-content: space-between; gap: 32px; margin-bottom: 32px; flex-wrap: wrap; }
.greeting-wave { font-size: 32px; margin-right: 8px; animation: wave 1.8s ease-in-out infinite; display: inline-block; transform-origin: 70% 70%; }
@keyframes wave { 0%,100% { transform: rotate(0deg); } 20% { transform: rotate(14deg); } 40% { transform: rotate(-8deg); } 60% { transform: rotate(10deg); } 80% { transform: rotate(-4deg); } }
.greeting-text { font-size: 26px; font-weight: 700; color: var(--text-primary); }
.greeting-name { font-size: 26px; font-weight: 800; background: linear-gradient(135deg, #6366F1, #8B5CF6, #EC4899); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }

.db-stats { display: flex; align-items: center; gap: 0; background: var(--bg-surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 10px 0; }
.stat-item { padding: 4px 24px; text-align: center; }
.stat-divider { width: 1px; height: 32px; background: var(--border); }
.stat-num { font-size: 26px; font-weight: 800; color: var(--text-primary); font-family: 'Inter', system-ui, sans-serif; font-variant-numeric: tabular-nums; }
.stat-num.accent { color: var(--accent); }
.stat-num.gold { color: var(--warning); }
.stat-label { font-size: 11px; color: var(--text-muted); letter-spacing: 0.04em; text-transform: uppercase; margin-top: 2px; }

/* ── Middle: Quick Actions + Recent ── */
.db-middle { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 24px; }
.quick-actions { display: flex; flex-direction: column; gap: 12px; }
.qa-card {
  display: flex; align-items: center; gap: 16px; padding: 18px 20px;
  background: var(--bg-surface); border: 1px solid var(--border); border-radius: var(--radius-lg);
  cursor: pointer; transition: all 0.2s ease; text-align: left; font-family: inherit; color: inherit; width: 100%;
}
.qa-card:hover { border-color: var(--primary); transform: translateX(4px); box-shadow: 0 4px 24px rgba(99,102,241,0.15); }
.qa-icon { width: 44px; height: 44px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.qa-play { background: linear-gradient(135deg, #6366F1, #8B5CF6); color: #fff; }
.qa-resume { background: linear-gradient(135deg, #10B981, #34D399); color: #fff; }
.qa-hr { background: linear-gradient(135deg, #EC4899, #F43F5E); color: #fff; }
.qa-history { background: linear-gradient(135deg, #F59E0B, #EF4444); color: #fff; }
.qa-body { flex: 1; min-width: 0; }
.qa-title { font-size: 15px; font-weight: 700; color: var(--text-primary); margin-bottom: 3px; }
.qa-desc { font-size: 12px; color: var(--text-muted); line-height: 1.5; }
.qa-arrow { color: var(--text-muted); font-size: 20px; flex-shrink: 0; transition: transform 0.2s; }
.qa-card:hover .qa-arrow { transform: translateX(3px); color: var(--primary-light); }

/* ── Recent Panel ── */
.recent-panel { background: var(--bg-surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 20px 24px; }
.panel-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.panel-head-title { font-size: 15px; font-weight: 700; color: var(--text-primary); }
.panel-head-more { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--primary-light); background: none; border: none; cursor: pointer; font-family: inherit; font-weight: 600; }
.panel-head-more .material-symbols-outlined { font-size: 14px; }
.panel-tag { font-size: 11px; color: var(--text-muted); border: 1px solid var(--border); padding: 2px 10px; border-radius: 999px; }

.recent-row { display: flex; align-items: center; gap: 12px; padding: 12px 0; border-bottom: 1px solid var(--border); cursor: pointer; transition: background 0.15s; }
.recent-row:last-child { border-bottom: none; }
.recent-row:hover { background: var(--bg-deep); margin: 0 -12px; padding-left: 12px; padding-right: 12px; border-radius: var(--radius-sm); }
.rr-position { flex: 1; font-size: 13px; font-weight: 600; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
.rr-diff { font-size: 11px; color: var(--text-muted); border: 1px solid var(--border); padding: 1px 8px; border-radius: 999px; flex-shrink: 0; }
.rr-score-bar { width: 60px; height: 5px; background: var(--bg-deep); border-radius: 3px; overflow: hidden; flex-shrink: 0; }
.rr-score-fill { height: 100%; border-radius: 3px; transition: width 0.6s ease; }
.rr-score { font-size: 14px; font-weight: 700; font-family: 'Inter', system-ui, sans-serif; width: 36px; text-align: right; flex-shrink: 0; }
.rr-date { font-size: 11px; color: var(--text-muted); flex-shrink: 0; }
.recent-empty { text-align: center; padding: 32px 0; color: var(--text-muted); font-size: 13px; }
.recent-empty .material-symbols-outlined { font-size: 40px; margin-bottom: 8px; display: block; opacity: 0.4; }

/* ── Bottom: Radar + Profile ── */
.db-bottom { display: grid; grid-template-columns: 1fr 320px; gap: 24px; }
.radar-card { background: var(--bg-surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 20px 24px 16px; }
.radar-chart { width: 100%; height: 280px; }
.profile-card { background: var(--bg-surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 28px 24px; display: flex; flex-direction: column; align-items: center; text-align: center; }
.pro-avatar-wrap { position: relative; width: 80px; height: 80px; border-radius: 50%; cursor: pointer; margin-bottom: 16px; overflow: hidden; }
.pro-avatar-img { width: 100%; height: 100%; object-fit: cover; }
.pro-avatar-txt { width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; font-size: 32px; font-weight: 700; color: var(--primary-light); background: var(--primary-soft); border-radius: 50%; }
.pro-avatar-cam { position: absolute; inset: 0; background: rgba(0,0,0,0.5); border-radius: 50%; display: flex; align-items: center; justify-content: center; opacity: 0; transition: opacity 0.2s; color: #fff; }
.pro-avatar-wrap:hover .pro-avatar-cam { opacity: 1; }
.pro-name { font-size: 18px; font-weight: 700; color: var(--text-primary); margin-bottom: 4px; }
.pro-email { font-size: 13px; color: var(--text-muted); margin-bottom: 20px; }
.pro-actions { display: flex; gap: 10px; }
.pro-btn { display: inline-flex; align-items: center; gap: 6px; padding: 8px 16px; border: 1px solid var(--border); border-radius: var(--radius-sm); background: transparent; color: var(--text-secondary); font-family: inherit; font-size: 13px; cursor: pointer; transition: all 0.2s; }
.pro-btn:hover { border-color: var(--primary); color: var(--primary-light); }
.pro-btn .material-symbols-outlined { font-size: 16px; }

/* ── Dialog (复用原版样式) ── */
.dialog-avatar-section { text-align: center; margin-bottom: 20px; }
.dialog-avatar { position: relative; width: 72px; height: 72px; border-radius: 50%; margin: 0 auto 8px; overflow: hidden; cursor: pointer; }
.dialog-avatar img, .dialog-avatar span { width: 100%; height: 100%; object-fit: cover; display: flex; align-items: center; justify-content: center; font-size: 28px; font-weight: 700; color: var(--primary-light); background: var(--primary-soft); }
.avatar-overlay { position: absolute; inset: 0; background: rgba(0,0,0,0.5); display: flex; align-items: center; justify-content: center; opacity: 0; transition: opacity 0.2s; color: #fff; border-radius: 50%; }
.dialog-avatar:hover .avatar-overlay { opacity: 1; }
.dialog-avatar-tip { font-size: 12px; color: var(--text-muted); margin: 8px 0 0; }
.dialog-form { margin-top: 8px; }

@media (max-width: 860px) {
  .db-middle { grid-template-columns: 1fr; }
  .db-bottom { grid-template-columns: 1fr; }
  .db-hero { flex-direction: column; align-items: flex-start; gap: 16px; }
  .db-stats { width: 100%; justify-content: center; }
}
</style>
