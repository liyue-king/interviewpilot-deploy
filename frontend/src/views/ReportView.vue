<script setup>
import { computed, nextTick, onMounted, onBeforeUnmount, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { getReport, getQuestionAnswer } from '@/api'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const reportId = ref(parseInt(route.params.id))
const report = ref(null)
const loading = ref(true)
const loadError = ref(false)
const barObserver = ref(null)
const radarChartRef = ref(null)
const expandedRounds = ref({})
const answerMap = ref({})
const loadingAnswer = ref({})
let chartInstance = null

const radarData = computed(() => report.value?.radar_data || null)

const barConfigs = computed(() => {
  const rd = radarData.value
  if (!rd) return []
  const dims = rd.dimensions || []
  const scores = rd.user_scores || []
  return dims.map((label, i) => ({
    id: `bar-${i}`,
    width: `${scores[i] || 0}%`,
    label,
    desc: label,
  }))
})

function loadReport() {
  getReport(reportId.value)
    .then((res) => {
      report.value = res.data
      nextTick(() => {
        updateRadarChart()
        initBarAnimations()
      })
    })
    .catch(() => {
      loadError.value = true
    })
    .finally(() => { loading.value = false })
}

function initBarAnimations() {
  if (barObserver.value) barObserver.value.disconnect()
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        const bar = entry.target
        bar.style.width = bar.dataset.width
      }
    })
  }, { threshold: 0.2 })

  barConfigs.value.forEach((cfg) => {
    const el = document.getElementById(cfg.id)
    if (el) {
      el.style.width = '0%'
      el.dataset.width = cfg.width
      observer.observe(el)
    }
  })
  barObserver.value = observer
}

function initRadarChart() {
  if (!radarChartRef.value) return
  chartInstance = echarts.init(radarChartRef.value)
  updateRadarChart()
  window.addEventListener('resize', () => chartInstance?.resize())
}

function updateRadarChart() {
  if (!chartInstance) return
  const rd = radarData.value
  if (!rd) return
  const dims = rd.dimensions || []
  chartInstance.setOption({
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(30,30,30,0.92)',
      borderColor: 'transparent',
      textStyle: { color: '#fff', fontSize: 13 },
      padding: [10, 14],
    },
    legend: {
      bottom: 0,
      data: ['您的得分', '平台平均'],
      textStyle: { color: 'var(--text-secondary)', fontSize: 12 },
      itemWidth: 10,
      itemHeight: 10,
      itemGap: 24,
    },
    radar: {
      center: ['50%', '48%'],
      radius: '62%',
      indicator: dims.map((name) => ({ name, max: 100 })),
      shape: 'polygon',
      splitNumber: 5,
      axisName: {
        color: 'var(--text-secondary)',
        fontSize: 12,
        borderRadius: 4,
        padding: [4, 8],
      },
      splitLine: {
        lineStyle: { color: 'rgba(0,0,0,0.08)', width: 1 },
      },
      splitArea: {
        show: true,
        areaStyle: {
          color: ['rgba(74,124,89,0.02)', 'rgba(74,124,89,0.04)', 'rgba(74,124,89,0.02)', 'rgba(74,124,89,0.04)', 'rgba(74,124,89,0.01)'],
        },
      },
      axisLine: {
        lineStyle: { color: 'rgba(0,0,0,0.10)', width: 1.5 },
      },
    },
    series: [
      {
        type: 'radar',
        emphasis: { lineStyle: { width: 3 } },
        data: [
          {
            value: rd.user_scores || [],
            name: '您的得分',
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
          },
          {
            value: rd.avg_scores || [],
            name: '平台平均',
            symbol: 'diamond',
            symbolSize: 7,
            lineStyle: { color: '#d4a574', width: 2, type: 'dashed', shadowBlur: 4, shadowColor: 'rgba(212,165,116,0.15)' },
            itemStyle: {
              color: '#d4a574',
              borderColor: '#fff',
              borderWidth: 1.5,
              shadowBlur: 4,
              shadowColor: 'rgba(212,165,116,0.12)',
            },
            areaStyle: {
              color: new echarts.graphic.RadialGradient(0.5, 0.5, 0.8, [
                { offset: 0, color: 'rgba(212,165,116,0.12)' },
                { offset: 1, color: 'rgba(212,165,116,0.01)' },
              ]),
            },
          },
        ],
      },
    ],
  })
}

function markLearned(interviewId, index) {
  if (report.value?.weak_points?.[index]) {
    report.value.weak_points[index].learned = true
  }
}

async function toggleAnswer(rd, i) {
  if (expandedRounds.value[i]) {
    expandedRounds.value[i] = false
    return
  }
  expandedRounds.value[i] = true

  const key = rd.question_id
  if (!key || answerMap.value[key] !== undefined) return
  if (rd.reference_answer) {
    answerMap.value[key || '_direct'] = rd.reference_answer
    return
  }
  loadingAnswer.value[key] = true
  try {
    const res = await getQuestionAnswer(key)
    answerMap.value[key] = res.data?.reference_answer || '暂无参考答案'
  } catch {
    ElMessage.error('获取答案失败')
  } finally {
    loadingAnswer.value[key] = false
  }
}

onMounted(() => {
  loadReport()
  initBarAnimations()
  initRadarChart()
})

onBeforeUnmount(() => {
  if (barObserver.value) barObserver.value.disconnect()
  chartInstance?.dispose()
})
</script>

<template>
  <div class="report-page">
    <TopNav />
    <main class="report-main">
      <!-- Loading / Error -->
      <div v-if="loading" class="report-status">加载中...</div>
      <div v-else-if="loadError" class="report-status report-error">报告加载失败，请返回重试</div>

      <!-- Header -->
      <header v-if="report" class="report-header">
        <h1 class="report-title">面试报告</h1>
        <div class="report-meta">
          <span class="meta-tag" v-if="report?.start_time">
            <span class="material-symbols-outlined" style="font-size:14px;">calendar_today</span>
            {{ report.start_time.slice(0, 10) }}
          </span>
          <span class="meta-tag" v-if="report?.position">{{ report.position }}</span>
          <span class="meta-tag" v-if="report?.difficulty">难度：{{ report.difficulty }}</span>
          <span v-if="userStore.isMember" class="meta-tag member-meta-tag">
            <span class="material-symbols-outlined" style="font-size:12px;">verified_user</span>
            会员专享报告
          </span>
        </div>
      </header>

      <div v-if="report" class="report-grid">
        <!-- Score Circle -->
        <section class="score-section">
          <div class="score-circle-wrapper">
            <svg class="score-svg" viewBox="0 0 256 256">
              <circle cx="128" cy="128" r="70" fill="none" stroke="var(--border)" stroke-width="12"></circle>
              <circle
                class="score-progress"
                cx="128" cy="128" r="70"
                fill="none"
                stroke="var(--primary)"
                stroke-linecap="round"
                stroke-width="12"
                stroke-dasharray="440"
                :stroke-dashoffset="440 - (440 * (report?.total_score || 0) / 100)"
                transform="rotate(-90 128 128)"
              ></circle>
            </svg>
            <div class="score-number">
              <span class="score-value">{{ report?.total_score ?? '--' }}</span>
              <span class="score-label">综合评分</span>
            </div>
          </div>
          <p class="score-summary" v-if="report?.summary">{{ report.summary }}</p>
          <div class="score-level" v-if="report?.total_score">
            <span class="level-badge">{{ report.total_score >= 85 ? '优秀' : report.total_score >= 70 ? '良好' : '需努力' }}</span>
          </div>
        </section>

        <!-- Radar Chart -->
        <section class="radar-section">
          <h3 class="section-title">技术胜任力模型</h3>
          <div ref="radarChartRef" class="radar-chart" id="radar-chart"></div>
        </section>
      </div>

      <!-- Dimension Bars -->
      <section class="dimension-section">
        <h2 class="section-title">核心能力指标</h2>
        <div class="dimension-grid">
          <div v-for="(bar, i) in barConfigs" :key="bar.id" class="dimension-card">
            <div class="dim-header">
              <span class="dim-label">{{ bar.label }}</span>
              <span class="dim-value">{{ bar.width }}</span>
            </div>
            <div class="dim-bar-track">
              <div :id="bar.id" class="dim-bar-fill" :data-width="bar.width" :style="{ transitionDelay: `${i * 0.1}s` }"></div>
            </div>
            <p class="dim-desc">{{ bar.desc }}</p>
          </div>
        </div>
      </section>

      <!-- Learning Paths -->
      <section class="learning-section">
        <h2 class="section-title">个性化学习路径</h2>
        <div class="learning-grid">
          <div v-for="(wp, i) in (report?.weak_points || [])" :key="i" class="learning-card">
            <div class="learning-header">
              <span class="priority-tag" :class="`priority-${i + 1}`">
                优先级: {{ ['高', '中', '低'][i] }}
              </span>
            </div>
            <h4 class="learning-title">{{ wp.knowledge }}</h4>
            <p class="learning-desc">{{ wp.description }}</p>
            <div class="learning-footer">
              <span class="learning-time">
                <span class="material-symbols-outlined" style="font-size:14px;">schedule</span>
                预计 {{ ['2', '1.5', '3'][i] }} 小时
              </span>
              <el-button size="small" round :disabled="wp.learned" @click="markLearned(reportId, i)">
                {{ wp.learned ? '已学习' : '开始学习' }}
              </el-button>
            </div>
          </div>
        </div>
      </section>

      <!-- Detailed Feedback -->
      <section class="feedback-section">
        <div class="feedback-header">
          <h3 class="section-title">面试亮点与建议</h3>
          <div class="feedback-actions">
            <span class="material-symbols-outlined" style="cursor:pointer; font-size:20px; color: var(--text-secondary);">content_copy</span>
            <span class="material-symbols-outlined" style="cursor:pointer; font-size:20px; color: var(--text-secondary);">share</span>
          </div>
        </div>
        <div class="feedback-list">
          <div
            v-for="(rd, i) in (report?.round_details || [])"
            :key="i"
            class="feedback-item"
            :class="{ 'is-expanded': expandedRounds[i] }"
            @click="toggleAnswer(rd, i)"
          >
            <div class="feedback-avatar">AI</div>
            <div class="feedback-body">
              <p class="feedback-round">问题 {{ rd.round }}：{{ rd.question?.slice(0, 30) }}...</p>
              <p class="feedback-text">{{ rd.feedback }}</p>

              <div v-if="expandedRounds[i]" class="answer-detail">
                <!-- Follow-up sub-questions -->
                <div v-if="rd.follow_ups?.length" class="followup-section">
                  <div class="followup-title">
                    <span class="material-symbols-outlined" style="font-size:16px;">subdirectory_arrow_right</span>
                    <span>追问记录 ({{ rd.follow_ups.length }})</span>
                  </div>
                  <div v-for="(fu, fi) in rd.follow_ups" :key="fi" class="followup-item">
                    <div class="followup-q">
                      <span class="followup-label">追问 {{ fu.sort_order || fi + 1 }}</span>
                      <p>{{ fu.question }}</p>
                    </div>
                    <div v-if="fu.answer" class="followup-a">
                      <span class="followup-label">回答</span>
                      <p>{{ fu.answer }}</p>
                    </div>
                    <div v-if="fu.total_score" class="followup-score">
                      评分: {{ fu.total_score }}
                    </div>
                  </div>
                </div>

                <!-- Reference Answer -->
                <div v-if="loadingAnswer[rd.question_id]" class="answer-loading">加载参考答案中...</div>
                <div v-else-if="answerMap[rd.question_id || '_direct']" class="answer-box">
                  <div class="answer-box-header">
                    <span class="material-symbols-outlined" style="font-size:16px;">lightbulb</span>
                    <span>参考答案</span>
                  </div>
                  <p class="answer-content">{{ answerMap[rd.question_id || '_direct'] }}</p>
                </div>

                <!-- User's Answer -->
                <div v-if="rd.user_answer" class="answer-box user-answer-box">
                  <div class="answer-box-header">
                    <span class="material-symbols-outlined" style="font-size:16px;">person</span>
                    <span>我的回答</span>
                  </div>
                  <p class="answer-content">{{ rd.user_answer }}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.report-page {
  background: var(--bg-base);
  min-height: 100vh;
  padding-top: 72px;
}

.report-main {
  max-width: 1200px;
  margin: 0 auto;
  padding: 32px 24px;
}

.report-status {
  text-align: center;
  padding: 80px 0;
  font-size: 16px;
  color: var(--text-secondary);
}
.report-error {
  color: var(--danger);
}

.report-header {
  margin-bottom: 32px;
}

.report-title {
  font-size: 32px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 12px;
}

.report-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.meta-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--text-secondary);
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 4px 12px;
}
.member-meta-tag {
  color: #c4944a;
  border-color: rgba(212,165,116,0.3);
  background: rgba(212,165,116,0.08);
  font-weight: 600;
}

/* Grid */
.report-grid {
  display: grid;
  grid-template-columns: 5fr 7fr;
  gap: 24px;
  margin-bottom: 32px;
}

/* Score */
.score-section {
  padding: 40px;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  background: var(--bg-card);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-card);
}

.score-circle-wrapper {
  position: relative;
  width: 256px;
  height: 256px;
}

.score-svg {
  width: 100%;
  height: 100%;
}

.score-progress {
  transition: stroke-dashoffset 1.5s cubic-bezier(0.4,0,0.2,1);
}

.score-number {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.score-value {
  font-size: 72px;
  font-weight: 800;
  color: var(--primary);
  line-height: 1;
}

.score-label {
  font-size: 13px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin-top: 4px;
}

.score-summary {
  margin-top: 24px;
  font-size: 15px;
  color: var(--text-secondary);
  line-height: 1.6;
  max-width: 320px;
}

.score-tags {
  display: flex;
  gap: 8px;
  margin-top: 16px;
  flex-wrap: wrap;
  justify-content: center;
}

.tag {
  background: var(--primary-light);
  color: var(--primary);
  padding: 4px 12px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
}

.score-level {
  margin-top: 20px;
}

.level-badge {
  display: inline-block;
  padding: 6px 20px;
  background: var(--primary);
  color: var(--on-primary);
  border-radius: 999px;
  font-size: 14px;
  font-weight: 700;
}

/* Radar */
.radar-section {
  padding: 24px;
  border-radius: 16px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
}

.section-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 20px;
}

.radar-chart {
  flex: 1;
  height: 360px;
}

/* Dimensions */
.dimension-section {
  margin-bottom: 32px;
}

.dimension-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.dimension-card {
  padding: 24px;
  border-radius: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-card);
  transition: transform 0.2s ease, background-color 0.2s ease;
}

.dimension-card:hover {
  background-color: var(--bg-hover);
}

.dim-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 16px;
}

.dim-label {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.dim-value {
  font-family: var(--font-mono);
  font-size: 14px;
  color: var(--primary);
  font-weight: 600;
}

.dim-bar-track {
  height: 8px;
  background: var(--bg-base);
  border-radius: 999px;
  overflow: hidden;
}

.dim-bar-fill {
  height: 100%;
  background: var(--primary);
  border-radius: 999px;
  transition: width 1s ease-out;
}

.dim-desc {
  font-size: 13px;
  color: var(--text-secondary);
  font-style: italic;
  margin-top: 12px;
}

/* Learning */
.learning-section {
  margin-bottom: 32px;
}

.learning-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.learning-card {
  padding: 24px;
  border-radius: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-card);
  transition: transform 0.2s ease, background-color 0.2s ease;
  display: flex;
  flex-direction: column;
}

.learning-card:hover {
  background-color: var(--bg-hover);
}

.learning-header {
  margin-bottom: 12px;
}

.priority-tag {
  font-size: 10px;
  font-family: var(--font-mono);
  padding: 3px 10px;
  border-radius: 4px;
  font-weight: 600;
}

.priority-1 { background: var(--danger-light); color: var(--danger); }
.priority-2 { background: rgba(212,165,116,0.15); color: var(--accent); }
.priority-3 { background: var(--bg-base); color: var(--text-muted); }

.learning-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.learning-desc {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.6;
  flex: 1;
}

.learning-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 16px;
}

.learning-time {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--text-secondary);
}

/* Feedback */
.feedback-section {
  border-radius: 16px;
  overflow: hidden;
  background: var(--bg-card);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-card);
}

.feedback-header {
  padding: 16px 24px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.feedback-actions {
  display: flex;
  gap: 12px;
}

.feedback-list {
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.feedback-item {
  display: flex;
  gap: 16px;
  padding: 16px;
  border-radius: 12px;
  background: var(--bg-base);
  cursor: pointer;
  transition: background-color 0.2s ease, box-shadow 0.2s ease;
}
.feedback-item:hover {
  background: var(--bg-hover);
}
.feedback-item.is-expanded {
  background: var(--bg-hover);
}

.feedback-avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: var(--primary-light);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--primary);
  font-weight: 700;
  font-size: 14px;
  flex-shrink: 0;
}

.feedback-body { flex: 1; }

.feedback-round {
  font-size: 12px;
  color: var(--primary);
  text-transform: uppercase;
  font-weight: 700;
  letter-spacing: 0.05em;
  margin-bottom: 4px;
}

.feedback-text {
  font-size: 15px;
  color: var(--text-primary);
  line-height: 1.6;
}

.answer-loading {
  margin-top: 12px;
  font-size: 13px;
  color: var(--text-muted);
  font-style: italic;
}

.answer-box {
  margin-top: 12px;
  padding: 14px 16px;
  border-radius: 8px;
  background: rgba(74,124,89,0.06);
  border: 1px solid rgba(74,124,89,0.15);
}

.answer-box-header {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: var(--primary);
  margin-bottom: 8px;
}

.answer-content {
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.7;
  white-space: pre-wrap;
}

/* Answer Detail (expanded) */
.answer-detail {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* Follow-up Section */
.followup-section {
  border: 1px solid rgba(212,165,116,0.2);
  border-radius: 10px;
  overflow: hidden;
  background: rgba(212,165,116,0.03);
}

.followup-title {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 14px;
  font-size: 13px;
  font-weight: 600;
  color: var(--accent);
  border-bottom: 1px solid rgba(212,165,116,0.12);
}

.followup-item {
  padding: 12px 14px;
  border-bottom: 1px solid rgba(212,165,116,0.08);
}
.followup-item:last-child {
  border-bottom: none;
}

.followup-q,
.followup-a {
  margin-bottom: 8px;
}
.followup-q:last-child,
.followup-a:last-child {
  margin-bottom: 0;
}

.followup-label {
  display: inline-block;
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--accent);
  margin-bottom: 4px;
  background: rgba(212,165,116,0.1);
  padding: 2px 8px;
  border-radius: 4px;
}

.followup-q p,
.followup-a p {
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.6;
  white-space: pre-wrap;
  margin: 0;
}

.followup-score {
  font-size: 13px;
  font-weight: 600;
  color: var(--primary);
  margin-top: 4px;
}

/* User Answer Box */
.user-answer-box {
  background: rgba(74,124,89,0.04);
  border: 1px solid rgba(74,124,89,0.12);
}

.user-answer-box .answer-box-header {
  color: var(--text-secondary);
}

@media (max-width: 1024px) {
  .report-grid {
    grid-template-columns: 1fr;
  }
  .dimension-grid,
  .learning-grid {
    grid-template-columns: 1fr;
  }
}
</style>
