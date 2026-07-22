<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getHistoryList } from '@/api'
import AppNav from '@/components/layout/AppNav.vue'
import AppFooter from '@/components/layout/AppFooter.vue'

const router = useRouter()

// 筛选值与数据库 interview_questions.category 一致
const positionFilters = [
  { label: '全部', value: '' },
  { label: 'Java', value: 'Java后端' },
  { label: 'Python', value: 'Python后端' },
  { label: '前端', value: '前端' },
]
const difficultyFilters = [
  { label: '全部', value: '' },
  { label: '初级', value: '初级' },
  { label: '中级', value: '中级' },
  { label: '高级', value: '高级' },
]

const activePosition = ref('')
const activeDifficulty = ref('')

const tableData = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(false)

function normalizeDifficulty(d) {
  if (!d) return ''
  const key = String(d).toLowerCase()
  const map = {
    junior: '初级', easy: '初级', 初级: '初级', 1: '初级',
    mid: '中级', middle: '中级', medium: '中级', normal: '中级', 中级: '中级', 2: '中级',
    senior: '高级', hard: '高级', 高级: '高级', 3: '高级',
  }
  return map[key] || d
}

function normalizeItem(raw, index) {
  return {
    index: (page.value - 1) * size + index + 1,
    id: raw.id ?? raw.interview_id ?? raw.report_id,
    position: raw.position || raw.position_name || raw.job || raw.job_name || '未知岗位',
    date: raw.created_at || raw.create_time || raw.date || raw.interview_date || raw.start_time || raw.updated_at || '',
    difficulty: normalizeDifficulty(raw.difficulty || raw.level || raw.difficulty_level),
    score: raw.score ?? raw.total_score ?? raw.overall_score ?? raw.final_score,
    duration: raw.duration_minutes ?? raw.duration ?? null,
    status: raw.status || '',
  }
}

function formatDate(s) {
  if (!s) return '—'
  const d = new Date(s)
  if (isNaN(d.getTime())) return s
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${y}-${m}-${day} ${hh}:${mm}`
}

function scoreType(score) {
  const s = Number(score)
  if (isNaN(s)) return 'info'
  if (s >= 85) return 'success'
  if (s >= 70) return ''
  return 'warning'
}

function scoreColor(score) {
  const s = Number(score)
  if (isNaN(s)) return 'var(--text-muted)'
  if (s >= 85) return 'var(--accent)'
  if (s >= 70) return 'var(--primary-light)'
  return 'var(--warning)'
}

function diffTagType(d) {
  if (d === '初级') return 'success'
  if (d === '中级') return ''
  if (d === '高级') return 'danger'
  return 'info'
}

function diffTagEffect(d) {
  if (d === '高级') return 'dark'
  return 'light'
}

function statusText(s) {
  const map = { ongoing: '进行中', completed: '已完成', ended: '已结束', cancelled: '已取消' }
  return map[s] || s || '—'
}

function statusType(s) {
  const map = { ongoing: 'warning', completed: 'success', ended: '', cancelled: 'info' }
  return map[s] || 'info'
}

function fetchList() {
  loading.value = true
  const params = { page: page.value, size }
  if (activePosition.value) params.position = activePosition.value
  if (activeDifficulty.value) params.difficulty = activeDifficulty.value
  getHistoryList(params)
    .then((res) => {
      const data = res.data || {}
      const list = data.items || data.list || []
      tableData.value = list.map(normalizeItem)
      total.value = data.total || 0
    })
    .catch(() => {
      tableData.value = []
      total.value = 0
    })
    .finally(() => {
      loading.value = false
    })
}

function setPosition(v) {
  activePosition.value = v
  page.value = 1
  fetchList()
}
function setDifficulty(v) {
  activeDifficulty.value = v
  page.value = 1
  fetchList()
}

function onPageChange(p) {
  page.value = p
  fetchList()
}

function goReport(id) {
  if (id == null) return
  router.push(`/report/${id}`)
}

function startInterview() {
  router.push('/interview/config')
}

const hasData = computed(() => !loading.value && tableData.value.length > 0)

onMounted(fetchList)
</script>

<template>
  <div class="history-page">
    <AppNav />

    <div class="page-bg">
      <div class="glow glow-1"></div>
      <div class="glow glow-2"></div>
    </div>

    <main class="page-wrap">
      <div class="container">
        <!-- Header -->
        <header class="page-header fade-in-up">
          <div class="header-badge">
            <span class="material-symbols-outlined" style="font-size: 14px">history</span>
            <span>面试记录</span>
          </div>
          <h1 class="page-title">面试历史</h1>
          <p class="page-subtitle">回顾你的每一次成长</p>
        </header>

        <!-- Filters -->
        <div class="filter-bar fade-in-up stagger-1">
          <div class="filter-group">
            <span class="filter-label">岗位</span>
            <div class="pills">
              <button
                v-for="f in positionFilters"
                :key="`pos-${f.value}`"
                class="pill"
                :class="{ active: activePosition === f.value }"
                @click="setPosition(f.value)"
              >{{ f.label }}</button>
            </div>
          </div>
          <div class="filter-divider"></div>
          <div class="filter-group">
            <span class="filter-label">难度</span>
            <div class="pills">
              <button
                v-for="f in difficultyFilters"
                :key="`diff-${f.value}`"
                class="pill"
                :class="{ active: activeDifficulty === f.value }"
                @click="setDifficulty(f.value)"
              >{{ f.label }}</button>
            </div>
          </div>
        </div>

        <!-- Table -->
        <div class="table-wrapper fade-in-up stagger-2">
          <el-table
            v-loading="loading"
            :data="tableData"
            stripe
            style="width: 100%"
            :header-cell-style="{ background: 'var(--bg-elevated)', color: 'var(--text-secondary)', fontWeight: 700, fontSize: '13px', textTransform: 'uppercase', letterSpacing: '0.04em' }"
            :row-style="{ cursor: 'pointer' }"
            :cell-style="{ padding: '14px 0' }"
            empty-text="暂无面试记录"
            @row-click="(row) => goReport(row.id)"
          >
            <el-table-column type="index" label="#" width="56" :index="(i) => (page - 1) * size + i + 1" />

            <el-table-column prop="position" label="岗位" min-width="140">
              <template #default="{ row }">
                <div class="cell-position">
                  <div class="pos-icon">
                    <span class="material-symbols-outlined">work</span>
                  </div>
                  <span class="pos-text">{{ row.position }}</span>
                </div>
              </template>
            </el-table-column>

            <el-table-column prop="difficulty" label="难度" width="100" align="center">
              <template #default="{ row }">
                <el-tag
                  v-if="row.difficulty"
                  :type="diffTagType(row.difficulty)"
                  :effect="diffTagEffect(row.difficulty)"
                  size="small"
                  round
                >{{ row.difficulty }}</el-tag>
                <span v-else class="text-muted">—</span>
              </template>
            </el-table-column>

            <el-table-column prop="score" label="得分" width="120" align="center">
              <template #default="{ row }">
                <span v-if="row.score != null" class="score-cell" :style="{ color: scoreColor(row.score) }">
                  {{ Number(row.score).toFixed(1) }}
                  <span class="score-unit">分</span>
                </span>
                <span v-else class="text-muted">—</span>
              </template>
            </el-table-column>

            <el-table-column prop="status" label="状态" width="100" align="center">
              <template #default="{ row }">
                <el-tag :type="statusType(row.status)" size="small" effect="plain" round>
                  {{ statusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column prop="duration" label="时长" width="90" align="center">
              <template #default="{ row }">
                <span v-if="row.duration" class="text-secondary">{{ row.duration }} min</span>
                <span v-else class="text-muted">—</span>
              </template>
            </el-table-column>

            <el-table-column prop="date" label="面试时间" width="170">
              <template #default="{ row }">
                <div class="cell-date">
                  <span class="material-symbols-outlined date-icon">schedule</span>
                  <span class="text-secondary">{{ formatDate(row.date) }}</span>
                </div>
              </template>
            </el-table-column>

            <el-table-column label="操作" width="130" align="center" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" size="small" plain round @click.stop="goReport(row.id)">
                  <span class="material-symbols-outlined" style="font-size: 14px; margin-right: 2px">description</span>
                  报告
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- Empty State (when no data and not loading) -->
          <div v-if="!loading && !hasData" class="empty-state">
            <div class="empty-icon">
              <span class="material-symbols-outlined">inbox</span>
            </div>
            <p class="empty-text">暂无面试记录，去开始一次面试吧</p>
            <button class="btn btn-primary" @click="startInterview">
              <span class="material-symbols-outlined">rocket_launch</span>
              立即开始面试
            </button>
          </div>
        </div>

        <!-- Pagination -->
        <div v-if="hasData && total > size" class="pagination-wrap">
          <el-pagination
            background
            layout="prev, pager, next"
            :current-page="page"
            :page-size="size"
            :total="total"
            @current-change="onPageChange"
          />
        </div>
      </div>
    </main>

    <AppFooter />
  </div>
</template>

<style scoped>
.history-page {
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
  filter: blur(110px);
  animation: float 14s ease-in-out infinite;
}
.glow-1 {
  top: -15%;
  left: -10%;
  width: 50%;
  height: 55%;
  background: radial-gradient(ellipse, var(--primary-glow), transparent 60%);
}
.glow-2 {
  bottom: -20%;
  right: -10%;
  width: 45%;
  height: 50%;
  background: radial-gradient(ellipse, var(--accent-glow), transparent 60%);
  animation-direction: reverse;
}

.page-wrap {
  position: relative;
  z-index: 1;
  padding-top: 72px;
  padding-bottom: 80px;
}

/* ── Header ── */
.page-header {
  text-align: center;
  margin-bottom: 36px;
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
  font-size: 44px;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  margin-bottom: 10px;
}
.page-subtitle {
  font-size: 16px;
  color: var(--text-secondary);
}

/* ── Filter Bar ── */
.filter-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 20px;
  padding: 18px 22px;
  background: rgba(22, 27, 38, 0.6);
  backdrop-filter: blur(16px) saturate(180%);
  -webkit-backdrop-filter: blur(16px) saturate(180%);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  margin-bottom: 24px;
}
.filter-group {
  display: flex;
  align-items: center;
  gap: 12px;
}
.filter-label {
  font-size: 12px;
  font-weight: 700;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}
.filter-divider {
  width: 1px;
  height: 22px;
  background: var(--border);
}
.pills {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.pill {
  padding: 7px 16px;
  border-radius: var(--radius-full);
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
}
.pill:hover {
  border-color: var(--border-strong);
  color: var(--text-primary);
  background: var(--bg-hover);
}
.pill.active {
  background: var(--gradient-primary);
  border-color: transparent;
  color: #fff;
  box-shadow: 0 4px 14px rgba(99, 102, 241, 0.35);
}

/* ── Table Wrapper ── */
.table-wrapper {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  overflow: hidden;
}

/* ── Table 内部样式 ── */
.cell-position {
  display: flex;
  align-items: center;
  gap: 10px;
}
.pos-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: var(--primary-soft);
  border: 1px solid var(--border-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.pos-icon .material-symbols-outlined {
  font-size: 18px;
  color: var(--primary-light);
}
.pos-text {
  font-weight: 600;
  color: var(--text-primary);
}

.score-cell {
  font-family: var(--font-mono);
  font-size: 22px;
  font-weight: 800;
  line-height: 1;
}
.score-unit {
  font-size: 12px;
  font-weight: 600;
  opacity: 0.7;
  margin-left: 2px;
}

.cell-date {
  display: flex;
  align-items: center;
  gap: 6px;
}
.date-icon {
  font-size: 15px;
  color: var(--text-muted);
}

.text-muted {
  color: var(--text-muted);
}
.text-secondary {
  color: var(--text-secondary);
  font-size: 13px;
}

/* ── Empty ── */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 64px 24px;
  text-align: center;
}
.empty-icon {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: var(--primary-soft);
  border: 1px solid var(--border-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 20px;
}
.empty-icon .material-symbols-outlined {
  font-size: 36px;
  color: var(--primary-light);
}
.empty-text {
  font-size: 15px;
  color: var(--text-secondary);
  margin-bottom: 24px;
}

/* ── Pagination ── */
.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}

/* ── Element Plus Table 深色覆盖 ── */
:deep(.el-table) {
  --el-table-bg-color: transparent;
  --el-table-tr-bg-color: transparent;
  --el-table-row-hover-bg-color: var(--bg-hover);
  --el-table-current-row-bg-color: var(--primary-soft);
  --el-table-border-color: var(--border);
  --el-table-header-bg-color: var(--bg-elevated);
  --el-table-header-text-color: var(--text-secondary);
  --el-table-text-color: var(--text-primary);
  --el-table-fixed-box-shadow: 0 0 10px rgba(0, 0, 0, 0.4);
}
:deep(.el-table__row:hover > td) {
  background-color: var(--bg-hover) !important;
}
:deep(.el-table__row.el-table__row--striped > td) {
  background-color: rgba(255, 255, 255, 0.015) !important;
}
:deep(.el-table__row.el-table__row--striped:hover > td) {
  background-color: var(--bg-hover) !important;
}
:deep(.el-table__body-wrapper) {
  scrollbar-width: thin;
}
:deep(.el-table__empty-text) {
  color: var(--text-muted);
}
:deep(.el-button--primary.is-plain) {
  --el-button-bg-color: var(--primary-soft);
  --el-button-border-color: var(--border-primary);
  --el-button-hover-bg-color: var(--primary);
  --el-button-hover-border-color: var(--primary);
  --el-button-text-color: var(--primary-light);
  --el-button-hover-text-color: #fff;
}
:deep(.el-tag) {
  font-weight: 600;
  border-width: 1px;
}
:deep(.el-tag--dark.el-tag--danger) {
  --el-tag-bg-color: var(--danger);
  --el-tag-border-color: var(--danger);
  --el-tag-text-color: #fff;
}
:deep(.el-loading-mask) {
  background: rgba(15, 20, 25, 0.7);
  backdrop-filter: blur(4px);
}

/* ── Responsive ── */
@media (max-width: 768px) {
  .page-title {
    font-size: 32px;
  }
  .filter-bar {
    flex-direction: column;
    align-items: flex-start;
    gap: 14px;
  }
  .filter-divider {
    display: none;
  }
}
</style>
