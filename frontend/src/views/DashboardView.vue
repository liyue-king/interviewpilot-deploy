<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { useUserStore } from '@/stores/user'
import { getAbilityRadar, getHistoryList } from '@/api'
import { Calendar, EditPen, Lock } from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()
const radarChartRef = ref(null)
let chartInstance = null

const timeGreeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 12) return '早上好'
  if (hour < 18) return '下午好'
  return '晚上好'
})

const recentInterviews = ref([])

onMounted(() => {
  initRadarChart()
  fetchRadarData()
  fetchRecentInterviews()
})

onBeforeUnmount(() => {
  chartInstance?.dispose()
})

function buildRadarOption(dimensions, scores) {
  return {
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(30,30,30,0.92)',
      borderColor: 'transparent',
      textStyle: { color: '#fff', fontSize: 13 },
      padding: [10, 14],
    },
    radar: {
      center: ['50%', '46%'],
      radius: '60%',
      indicator: dimensions.map((name) => ({ name, max: 100 })),
      splitNumber: 5,
      shape: 'polygon',
      axisName: {
        color: 'var(--text-secondary)',
        fontSize: 12,
        borderRadius: 4,
        padding: [4, 8],
      },
      splitLine: { lineStyle: { color: 'rgba(0,0,0,0.06)', width: 1 } },
      splitArea: {
        show: true,
        areaStyle: {
          color: ['rgba(74,124,89,0.02)', 'rgba(74,124,89,0.04)', 'rgba(74,124,89,0.02)', 'rgba(74,124,89,0.04)', 'rgba(74,124,89,0.01)'],
        },
      },
      axisLine: { lineStyle: { color: 'rgba(0,0,0,0.10)', width: 1.5 } },
    },
    series: [
      {
        type: 'radar',
        emphasis: { lineStyle: { width: 3 } },
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { color: '#4a7c59', width: 2.5, shadowBlur: 8, shadowColor: 'rgba(74,124,89,0.3)' },
        itemStyle: {
          color: '#4a7c59',
          borderColor: '#fff',
          borderWidth: 2,
          shadowBlur: 6,
          shadowColor: 'rgba(74,124,89,0.25)',
        },
        areaStyle: {
          color: new echarts.graphic.RadialGradient(0.5, 0.5, 0.8, [
            { offset: 0, color: 'rgba(74,124,89,0.22)' },
            { offset: 1, color: 'rgba(74,124,89,0.04)' },
          ]),
        },
        data: [{ value: scores, name: '当前水平' }],
      },
    ],
  }
}

function initRadarChart() {
  if (!radarChartRef.value) return
  chartInstance = echarts.init(radarChartRef.value)
  window.addEventListener('resize', () => chartInstance?.resize())
}

function fetchRadarData() {
  getAbilityRadar()
    .then((res) => {
      const data = res.data || {}
      if (data.dimensions?.length && data.scores?.length) {
        chartInstance?.setOption(buildRadarOption(data.dimensions, data.scores))
      }
    })
    .catch(() => {})
}

function fetchRecentInterviews() {
  getHistoryList({ page: 1, size: 5 })
    .then((res) => {
      if (res.code === 0 && res.data) {
        recentInterviews.value = (res.data.items || []).map((item) => ({
          position: item.position,
          difficulty: item.difficulty,
          score: item.total_score,
          date: item.start_time?.slice(0, 10) || '',
        }))
      }
    })
    .catch(() => {})
}

function startInterview() {
  router.push('/interview/config')
}
</script>

<template>
  <div class="dashboard-page">
    <TopNav />
    <main class="dashboard-main">
      <section class="hero-band">
        <div class="hero-copy">
          <div class="eyebrow">面试训练台</div>
          <h1>{{ timeGreeting }}，{{ userStore.username || '访客' }}</h1>
          <p>今天把一次面试练成更稳的版本。下面这些内容会直接反映你的训练状态。</p>
          <div class="hero-actions">
            <el-button type="primary" size="large" @click="startInterview">
              <span class="material-symbols-outlined filled">chat</span>
              开始面试
            </el-button>
            <el-button size="large" plain @click="router.push('/analysis')">查看分析</el-button>
          </div>
        </div>
        <div class="hero-metrics">
          <div class="metric">
            <span>累计面试</span>
            <strong>{{ userStore.interviewCount || 0 }}</strong>
          </div>
          <div class="metric">
            <span>平均得分</span>
            <strong>{{ userStore.avgScore }}</strong>
          </div>
          <div class="metric">
            <span>最高得分</span>
            <strong>{{ userStore.highestScore }}</strong>
          </div>
          <div class="metric">
            <span>在练技能</span>
            <strong>{{ recentInterviews.length || 0 }}</strong>
          </div>
        </div>
      </section>

      <section class="dashboard-grid">
        <aside class="sidebar-card">
          <div class="profile-head">
            <div class="avatar">{{ userStore.username?.charAt(0)?.toUpperCase() || 'U' }}</div>
            <div>
              <h2>{{ userStore.username || '未登录用户' }}</h2>
              <p>{{ userStore.email || '未绑定邮箱' }}</p>
            </div>
          </div>
          <div class="side-actions">
            <el-button class="side-btn" plain><EditPen /> 编辑资料</el-button>
            <el-button class="side-btn" plain><Lock /> 修改密码</el-button>
          </div>
          <div class="side-stats">
            <div><span>面试次数</span><strong>{{ userStore.interviewCount || '--' }}</strong></div>
            <div><span>平均得分</span><strong>{{ userStore.avgScore }}</strong></div>
            <div><span>最高得分</span><strong>{{ userStore.highestScore }}</strong></div>
          </div>
        </aside>

        <section class="main-panels">
          <div class="chart-card">
            <div class="panel-head">
              <h3>能力画像</h3>
              <span>当前训练水平</span>
            </div>
            <div ref="radarChartRef" class="radar-chart"></div>
          </div>

          <div class="activity-card">
            <div class="panel-head">
              <h3>最近训练</h3>
              <router-link to="/history">查看全部</router-link>
            </div>
            <div class="activity-list" v-if="recentInterviews.length">
              <article v-for="item in recentInterviews" :key="item.position + item.date" class="activity-row">
                <div class="activity-icon">
                  <span class="material-symbols-outlined filled">terminal</span>
                </div>
                <div class="activity-meta">
                  <strong>{{ item.position }}</strong>
                  <span>{{ item.date }} · {{ item.difficulty }}</span>
                </div>
                <div class="activity-score">{{ item.score ?? '--' }}</div>
              </article>
            </div>
            <div v-else class="empty-activity">暂无训练记录，去开始一次面试吧</div>
          </div>
        </section>
      </section>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.dashboard-page { min-height: 100vh; background: var(--bg-base); padding-top: 72px; }
.dashboard-main { max-width: 1200px; margin: 0 auto; padding: 24px; }
.hero-band {
  display: grid; grid-template-columns: 1.35fr 1fr; gap: 20px;
  padding: 24px; border: 1px solid var(--border); border-radius: 16px;
  background: linear-gradient(180deg, rgba(74,124,89,0.08), rgba(255,255,255,0.65));
  box-shadow: var(--shadow-card);
}
.eyebrow { font-size: 12px; letter-spacing: .12em; text-transform: uppercase; color: var(--primary); font-weight: 700; }
.hero-copy h1 { margin-top: 10px; font-size: 34px; color: var(--text-primary); line-height: 1.2; }
.hero-copy p { margin-top: 10px; color: var(--text-secondary); font-size: 15px; max-width: 52ch; line-height: 1.7; }
.hero-actions { display: flex; gap: 12px; margin-top: 18px; flex-wrap: wrap; }
.hero-actions :deep(.el-button) { border-radius: 10px; }
.hero-actions .material-symbols-outlined { font-size: 18px; margin-right: 6px; }
.hero-metrics { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
.metric { padding: 16px; border-radius: 14px; background: var(--bg-card); border: 1px solid var(--border); }
.metric span { display: block; font-size: 12px; color: var(--text-secondary); }
.metric strong { display: block; margin-top: 8px; font-size: 26px; color: var(--text-primary); }
.dashboard-grid { display: grid; grid-template-columns: 280px 1fr; gap: 20px; margin-top: 20px; }
.sidebar-card, .chart-card, .activity-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; box-shadow: var(--shadow-card); }
.sidebar-card { padding: 20px; }
.profile-head { display: flex; gap: 14px; align-items: center; padding-bottom: 18px; border-bottom: 1px solid var(--border); }
.avatar { width: 72px; height: 72px; border-radius: 18px; background: var(--primary); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 28px; font-weight: 700; }
.profile-head h2 { font-size: 20px; color: var(--text-primary); }
.profile-head p { margin-top: 4px; color: var(--text-secondary); font-size: 13px; }
.side-actions { display: grid; gap: 10px; padding: 18px 0; }
.side-btn { justify-content: flex-start; border-radius: 10px; }
.side-stats { display: grid; gap: 10px; padding-top: 18px; border-top: 1px solid var(--border); }
.side-stats div { display: flex; justify-content: space-between; color: var(--text-secondary); font-size: 14px; }
.side-stats strong { color: var(--text-primary); }
.main-panels { display: grid; gap: 20px; }
.chart-card, .activity-card { padding: 20px; }
.panel-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; gap: 12px; }
.panel-head h3 { font-size: 18px; color: var(--text-primary); }
.panel-head span, .panel-head a { color: var(--text-secondary); font-size: 13px; text-decoration: none; }
.radar-chart { height: 360px; }
.activity-list { display: grid; gap: 10px; }
.activity-row {
  display: grid; grid-template-columns: 48px 1fr auto; gap: 14px; align-items: center;
  padding: 14px 16px; border-radius: 12px; background: var(--bg-base); border: 1px solid var(--border);
}
.activity-icon { width: 48px; height: 48px; border-radius: 12px; display: flex; align-items: center; justify-content: center; background: var(--primary-light); color: var(--primary); }
.activity-meta strong { display: block; color: var(--text-primary); font-size: 15px; }
.activity-meta span { display: block; margin-top: 4px; color: var(--text-secondary); font-size: 13px; }
.activity-score { font-size: 24px; font-weight: 700; color: var(--primary); }
.empty-activity { text-align: center; padding: 40px 0; color: var(--text-muted); font-size: 14px; }
@media (max-width: 1024px) {
  .hero-band, .dashboard-grid { grid-template-columns: 1fr; }
}
</style>
