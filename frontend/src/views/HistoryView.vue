<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { deleteReport, getHistoryList } from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { Search } from '@element-plus/icons-vue'

const router = useRouter()
const historyList = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const filterPosition = ref('')
const searchQuery = ref('')
const timeRange = ref('7')

const positions = ['全部', 'Java', 'Python', '前端']

const filteredHistory = computed(() => {
  const now = new Date()
  const days = timeRange.value === 'all' ? Infinity : Number(timeRange.value)
  return historyList.value.filter((item) => {
    const matchesSearch = !searchQuery.value || `${item.position} ${item.difficulty} ${item.total_score ?? ''}`.toLowerCase().includes(searchQuery.value.toLowerCase())
    const matchesPosition = !filterPosition.value || filterPosition.value === '全部' || item.position?.includes(filterPosition.value)
    const itemDate = item.start_time ? new Date(item.start_time) : null
    const matchesTime = !itemDate || days === Infinity || ((now - itemDate) / 86400000) <= days
    return matchesSearch && matchesPosition && matchesTime
  })
})

onMounted(() => loadHistory())

watch([filterPosition, timeRange], () => {
  currentPage.value = 1
  loadHistory()
})

async function loadHistory() {
  loading.value = true
  try {
    const params = { page: currentPage.value, size: pageSize.value }
    if (filterPosition.value && filterPosition.value !== '全部') params.position = filterPosition.value
    const res = await getHistoryList(params)
    historyList.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (e) {
    historyList.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function applyTimeRange(range) {
  timeRange.value = range
  loadHistory()
}

async function handleDelete(id) {
  try {
    await ElMessageBox.confirm('确定要删除这条面试记录吗？', '提示', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await deleteReport(id)
    ElMessage.success('删除成功')
    await loadHistory()
  } catch {}
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' })
}

function formatTime(dateStr) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

function getStatusText(status) {
  return status === 'finished' ? '已完成' : '已放弃'
}
</script>

<template>
  <div class="history-page">
    <TopNav />
    <main class="history-main">
      <header class="page-head">
        <div>
          <div class="eyebrow">面试档案</div>
          <h1>历史记录</h1>
          <p>筛选、搜索、删除都在这里完成。记录会直接从数据库中移除。</p>
        </div>
        <div class="head-metrics">
          <div><span>记录总数</span><strong>{{ total }}</strong></div>
          <div><span>当前页</span><strong>{{ currentPage }}</strong></div>
        </div>
      </header>

      <section class="toolbar">
        <div class="pill-group">
          <button :class="{ active: timeRange === '7' }" @click="applyTimeRange('7')">7天</button>
          <button :class="{ active: timeRange === '30' }" @click="applyTimeRange('30')">30天</button>
          <button :class="{ active: timeRange === '90' }" @click="applyTimeRange('90')">90天</button>
          <button :class="{ active: timeRange === 'all' }" @click="applyTimeRange('all')">全部</button>
        </div>
        <el-select v-model="filterPosition" class="position-select" placeholder="岗位筛选">
          <el-option v-for="p in positions" :key="p" :label="p" :value="p" />
        </el-select>
        <el-input v-model="searchQuery" class="search-input" :prefix-icon="Search" placeholder="搜索岗位、难度、分数" clearable />
      </section>

      <section class="table-card">
        <el-table :data="filteredHistory" :loading="loading" style="width:100%">
          <el-table-column label="时间" min-width="140">
            <template #default="{ row }">
              <div class="date">{{ formatDate(row.start_time) }}</div>
              <div class="time">{{ formatTime(row.start_time) }}</div>
            </template>
          </el-table-column>
          <el-table-column label="岗位" min-width="180">
            <template #default="{ row }">
              <div class="position">{{ row.position }}</div>
            </template>
          </el-table-column>
          <el-table-column label="难度" min-width="100">
            <template #default="{ row }">
              <el-tag round>{{ row.difficulty }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="分数" min-width="90">
            <template #default="{ row }">
              <span class="score">{{ row.total_score ?? '--' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" min-width="100">
            <template #default="{ row }">
              <span class="status" :class="{ ended: row.status !== 'finished' }">{{ getStatusText(row.status) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" min-width="200" align="right">
            <template #default="{ row }">
              <div class="actions">
                <el-button size="small" plain @click="router.push(`/report/${row.interview_id}`)">查看</el-button>
                <el-button size="small" plain @click="router.push('/interview/config')">再练一次</el-button>
                <el-button size="small" type="danger" plain @click="handleDelete(row.interview_id)">删除</el-button>
              </div>
            </template>
          </el-table-column>
        </el-table>
      </section>

      <footer class="pager-row">
        <span>显示 {{ filteredHistory.length }} 条，共 {{ total }} 条</span>
        <el-pagination v-model:current-page="currentPage" :page-size="pageSize" :total="total" layout="prev, pager, next" @current-change="loadHistory" />
      </footer>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.history-page { min-height: 100vh; background: var(--bg-base); padding-top: 72px; }
.history-main { max-width: 1200px; margin: 0 auto; padding: 24px; }
.page-head { display: flex; justify-content: space-between; gap: 20px; align-items: flex-end; margin-bottom: 18px; flex-wrap: wrap; }
.eyebrow { color: var(--primary); font-size: 12px; text-transform: uppercase; letter-spacing: .12em; font-weight: 700; }
.page-head h1 { font-size: 32px; color: var(--text-primary); margin-top: 8px; }
.page-head p { color: var(--text-secondary); margin-top: 8px; }
.head-metrics { display: flex; gap: 12px; }
.head-metrics div, .table-card, .toolbar { background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; box-shadow: var(--shadow-card); }
.head-metrics div { padding: 14px 18px; min-width: 120px; }
.head-metrics span { display: block; font-size: 12px; color: var(--text-secondary); }
.head-metrics strong { display: block; margin-top: 6px; font-size: 22px; color: var(--text-primary); }
.toolbar { display: grid; grid-template-columns: auto 180px 1fr; gap: 12px; padding: 14px; margin-bottom: 16px; align-items: center; }
.pill-group { display: inline-flex; background: var(--bg-base); padding: 4px; border-radius: 12px; border: 1px solid var(--border); }
.pill-group button { border: 0; background: transparent; padding: 8px 14px; border-radius: 9px; color: var(--text-secondary); cursor: pointer; }
.pill-group button.active { background: var(--primary); color: #fff; }
.position-select, .search-input { width: 100%; }
.table-card { padding: 6px 0; overflow: hidden; }
.date { font-weight: 600; color: var(--text-primary); }
.time { font-size: 12px; color: var(--text-secondary); margin-top: 2px; }
.position { font-weight: 600; color: var(--text-primary); }
.score { font-weight: 700; color: var(--primary); }
.status { color: var(--primary); }
.status.ended { color: var(--text-secondary); }
.actions { display: flex; justify-content: flex-end; gap: 8px; flex-wrap: wrap; }
.pager-row { display: flex; justify-content: space-between; align-items: center; gap: 16px; margin-top: 16px; color: var(--text-secondary); }
@media (max-width: 900px) {
  .toolbar { grid-template-columns: 1fr; }
  .pager-row { flex-direction: column; align-items: flex-start; }
}
</style>
