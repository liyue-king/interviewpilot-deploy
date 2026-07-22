<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import AppNav from '@/components/layout/AppNav.vue'
import AppFooter from '@/components/layout/AppFooter.vue'
import { getReport, getQuestionAnswer } from '@/api'

const router = useRouter()
const route = useRoute()
const interviewId = computed(() => route.params.id)

// ── 报告数据 ──
const loading = ref(true)
const report = ref(null)
const radarData = ref({ dimensions: [], user_scores: [], avg_scores: [] })
const dimensions = ref([])
const weakPoints = ref([])
const qaList = ref([])

const score = ref(0)
const summary = ref('')
const interviewDate = ref('')
const position = ref('')
const difficulty = ref('')
const isMemberOnly = ref(false)

const ratingInfo = computed(() => {
  const s = score.value
  if (s >= 85) return { label: '优秀', cls: 'rating-excellent' }
  if (s >= 70) return { label: '良好', cls: 'rating-good' }
  return { label: '需努力', cls: 'rating-need' }
})

// 环形进度
const RING_RADIUS = 120
const CIRCUM = 2 * Math.PI * RING_RADIUS
const ringOffset = ref(CIRCUM)
watch(score, (val) => {
  const ratio = Math.min(100, Math.max(0, val)) / 100
  ringOffset.value = CIRCUM * (1 - ratio)
})

// ── ECharts ──
const radarEl = ref(null)
let chartInst = null

function renderRadar() {
  if (!radarEl.value) return
  if (!chartInst) {
    chartInst = echarts.init(radarEl.value)
  }
  const dims = radarData.value.dimensions || []
  const userScores = radarData.value.user_scores || []
  const avgScores = radarData.value.avg_scores || []
  const maxVal = Math.max(100, ...userScores, ...avgScores)
  chartInst.setOption({
    backgroundColor: 'transparent',
    tooltip: { trigger: 'item' },
    legend: {
      data: ['我的得分', '平均得分'],
      top: 10,
      right: 16,
      textStyle: { color: '#9CA3AF', fontSize: 12 },
      itemWidth: 14,
      itemHeight: 8,
    },
    radar: {
      indicator: dims.map((name) => ({ name, max: maxVal })),
      center: ['50%', '55%'],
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
            value: userScores,
            name: '我的得分',
            lineStyle: { color: '#6366F1', width: 2 },
            itemStyle: { color: '#818CF8' },
            areaStyle: { color: 'rgba(99,102,241,0.25)' },
            symbolSize: 5,
          },
          {
            value: avgScores,
            name: '平均得分',
            lineStyle: { color: '#F59E0B', width: 2, type: 'dashed' },
            itemStyle: { color: '#F59E0B' },
            areaStyle: { opacity: 0 },
            symbolSize: 4,
          },
        ],
      },
    ],
  })
}

function onResize() {
  chartInst && chartInst.resize()
}

// ── 能力维度进度条动画 ──
const dimensionRefs = ref([])
function setDimensionRef(el, idx) {
  if (el) dimensionRefs.value[idx] = el
}
let dimensionObserver = null
function observeDimensions() {
  if (dimensionObserver) dimensionObserver.disconnect()
  dimensionObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        const el = entry.target
        const fill = el.querySelector('.dim-fill')
        if (fill) {
          const target = el.getAttribute('data-score') || 0
          fill.style.width = target + '%'
        }
        dimensionObserver.unobserve(el)
      }
    })
  }, { threshold: 0.2 })
  dimensionRefs.value.forEach((el) => el && dimensionObserver.observe(el))
}

// ── 面试详情展开 ──
const expanded = ref({})
const detailLoading = ref({})
const detailCache = ref({})

function toggleExpand(idx) {
  expanded.value[idx] = !expanded.value[idx]
  if (expanded.value[idx] && !detailCache.value[idx]) {
    loadDetail(idx)
  }
}

async function loadDetail(idx) {
  const item = qaList.value[idx]
  if (!item) return
  detailLoading.value[idx] = true
  try {
    const qid = item.question_id || item.id
    const res = await getQuestionAnswer(qid)
    detailCache.value[idx] = res.data || {}
  } catch (e) {
    detailCache.value[idx] = { reference_answer: '加载失败', follow_ups: [], user_answer: item.user_answer || '' }
  } finally {
    detailLoading.value[idx] = false
  }
}

// ── 薄弱点优先级映射 ──
function priorityStyle(p) {
  const key = (p || '').toLowerCase()
  if (key.includes('高') || key === 'high') return { color: 'var(--danger)', label: '高优先级' }
  if (key.includes('中') || key === 'medium') return { color: 'var(--warning)', label: '中优先级' }
  return { color: 'var(--accent)', label: '低优先级' }
}

function startLearning(wp, idx) {
  ElMessage.success(`已加入学习计划：${wp.title || wp.knowledge || '知识点'}`)
}

// ── 初始化 ──
async function init() {
  loading.value = true
  try {
    const res = await getReport(interviewId.value)
    const data = res.data || {}
    report.value = data
    score.value = data.score ?? data.total_score ?? 0
    summary.value = data.summary || data.feedback || '本次面试整体表现稳定，建议针对薄弱维度持续训练。'
    interviewDate.value = data.interview_date || data.date || data.created_at || ''
    position.value = data.position || data.interview?.position || '未知岗位'
    difficulty.value = data.difficulty || data.interview?.difficulty || '中级'
    isMemberOnly.value = !!data.is_member_only

    radarData.value = {
      dimensions: data.radar_data?.dimensions || data.dimensions || [],
      user_scores: data.radar_data?.user_scores || data.user_scores || [],
      avg_scores: data.radar_data?.avg_scores || data.avg_scores || [],
    }

    dimensions.value =
      data.abilities ||
      data.dimensions_detail ||
      (radarData.value.dimensions || []).map((name, i) => ({
        name,
        score: radarData.value.user_scores?.[i] ?? 0,
        description: '',
      }))

    weakPoints.value = data.weak_points || data.weaknesses || []
    qaList.value = data.questions || data.qa_list || []

    await nextTick()
    renderRadar()
    observeDimensions()
  } catch (e) {
    ElMessage.error('加载报告失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  init()
  window.addEventListener('resize', onResize)
})
onUnmounted(() => {
  window.removeEventListener('resize', onResize)
  if (chartInst) {
    chartInst.dispose()
    chartInst = null
  }
  if (dimensionObserver) dimensionObserver.disconnect()
})
</script>

<template>
  <div class="report-page">
    <AppNav />

    <div class="container report-container">
      <!-- 报告头部 -->
      <header class="report-header fade-in-up">
        <div class="header-left">
          <div class="header-badge">
            <span class="material-symbols-outlined filled" style="font-size: 14px">analytics</span>
            AI 评估报告
          </div>
          <h1 class="report-title">面试报告</h1>
          <p class="report-subtitle">{{ summary }}</p>
        </div>
        <div class="header-tags">
          <span class="tag" v-if="interviewDate">
            <span class="material-symbols-outlined">calendar_today</span>
            {{ interviewDate }}
          </span>
          <span class="tag">
            <span class="material-symbols-outlined">work</span>
            {{ position }}
          </span>
          <span class="tag tag-warning">
            <span class="material-symbols-outlined">trending_up</span>
            {{ difficulty }}
          </span>
          <span class="tag tag-accent" v-if="isMemberOnly">
            <span class="material-symbols-outlined">workspace_premium</span>
            会员专享
          </span>
        </div>
      </header>

      <!-- 评分 + 雷达图 -->
      <section class="score-grid">
        <!-- 左侧：环形评分 -->
        <div class="card score-card">
          <div class="card-title">
            <span class="material-symbols-outlined">grade</span>
            综合评分
          </div>
          <div class="ring-wrap">
            <svg class="ring-svg" width="280" height="280" viewBox="0 0 280 280">
              <defs>
                <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stop-color="#818CF8" />
                  <stop offset="50%" stop-color="#6366F1" />
                  <stop offset="100%" stop-color="#EC4899" />
                </linearGradient>
              </defs>
              <circle cx="140" cy="140" :r="RING_RADIUS" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="14" />
              <circle
                cx="140"
                cy="140"
                :r="RING_RADIUS"
                fill="none"
                stroke="url(#grad)"
                stroke-width="14"
                stroke-linecap="round"
                :stroke-dasharray="CIRCUM"
                :stroke-dashoffset="ringOffset"
                transform="rotate(-90 140 140)"
                class="ring-progress"
              />
            </svg>
            <div class="ring-center">
              <div class="ring-score gradient-text">{{ score }}</div>
              <div class="ring-label">综合评分</div>
              <div class="rating-badge" :class="ratingInfo.cls">{{ ratingInfo.label }}</div>
            </div>
          </div>
          <p class="score-summary">{{ summary }}</p>
        </div>

        <!-- 右侧：雷达图 -->
        <div class="card radar-card">
          <div class="card-title">
            <span class="material-symbols-outlined">radar</span>
            能力雷达
          </div>
          <div ref="radarEl" class="radar-chart"></div>
          <div class="radar-legend">
            <span class="legend-item">
              <span class="legend-line" style="background: #6366F1"></span>
              我的得分
            </span>
            <span class="legend-item">
              <span class="legend-line dashed" style="background: #F59E0B"></span>
              平均得分
            </span>
          </div>
        </div>
      </section>

      <!-- 能力维度 -->
      <section class="section-block">
        <div class="section-head">
          <h2 class="section-title">
            <span class="material-symbols-outlined">insights</span>
            能力维度分析
          </h2>
          <p class="section-desc">多维度量化你的技术能力，识别优势与短板</p>
        </div>
        <div class="dim-grid">
          <div
            v-for="(dim, idx) in dimensions"
            :key="idx"
            class="dim-card"
            :ref="(el) => setDimensionRef(el, idx)"
            :data-score="dim.score || 0"
          >
            <div class="dim-head">
              <span class="dim-name">{{ dim.name }}</span>
              <span class="dim-score">{{ dim.score }}</span>
            </div>
            <div class="dim-bar">
              <div class="dim-fill" :style="{ width: '0%' }"></div>
            </div>
            <p class="dim-desc" v-if="dim.description">{{ dim.description }}</p>
          </div>
        </div>
      </section>

      <!-- 薄弱点学习路径 -->
      <section class="section-block">
        <div class="section-head">
          <h2 class="section-title">
            <span class="material-symbols-outlined">school</span>
            薄弱点学习路径
          </h2>
          <p class="section-desc">针对识别出的知识盲区，提供个性化学习建议</p>
        </div>
        <div class="wp-grid" v-if="weakPoints.length">
          <div
            v-for="(wp, idx) in weakPoints"
            :key="idx"
            class="wp-card"
            :style="{ '--wp-color': priorityStyle(wp.priority).color }"
          >
            <div class="wp-priority">{{ priorityStyle(wp.priority).label }}</div>
            <h3 class="wp-title">{{ wp.title || wp.knowledge || '知识点' }}</h3>
            <p class="wp-desc">{{ wp.description || wp.desc || '建议系统学习相关知识，巩固基础。' }}</p>
            <div class="wp-meta">
              <span class="wp-time" v-if="wp.estimated_time || wp.time">
                <span class="material-symbols-outlined" style="font-size: 14px">schedule</span>
                预计 {{ wp.estimated_time || wp.time }}
              </span>
            </div>
            <button class="btn btn-primary wp-btn" @click="startLearning(wp, idx)">
              <span class="material-symbols-outlined" style="font-size: 16px">play_arrow</span>
              开始学习
            </button>
          </div>
        </div>
        <div v-else class="empty-state">
          <span class="material-symbols-outlined">verified</span>
          <p>暂未识别到明显薄弱点，继续保持！</p>
        </div>
      </section>

      <!-- 面试详情 -->
      <section class="section-block">
        <div class="section-head">
          <h2 class="section-title">
            <span class="material-symbols-outlined">forum</span>
            面试详情回顾
          </h2>
          <p class="section-desc">展开查看每道题的反馈、追问与参考答案</p>
        </div>
        <div class="qa-list" v-if="qaList.length">
          <div
            v-for="(qa, idx) in qaList"
            :key="idx"
            class="qa-item"
            :class="{ expanded: expanded[idx] }"
          >
            <div class="qa-summary" @click="toggleExpand(idx)">
              <div class="qa-num">{{ String(idx + 1).padStart(2, '0') }}</div>
              <div class="qa-info">
                <div class="qa-question">{{ qa.question || qa.title }}</div>
                <div class="qa-feedback" v-if="qa.feedback || qa.score != null">
                  <span v-if="qa.score != null" class="qa-score">得分 {{ qa.score }}</span>
                  <span class="qa-feedback-text">{{ qa.feedback || '暂无反馈' }}</span>
                </div>
              </div>
              <span class="qa-arrow material-symbols-outlined">expand_more</span>
            </div>

            <div v-if="expanded[idx]" class="qa-detail">
              <div v-if="detailLoading[idx]" class="detail-loading">
                <div class="spinner"></div>
                <span>加载中...</span>
              </div>
              <template v-else-if="detailCache[idx]">
                <div class="detail-block">
                  <div class="detail-label">
                    <span class="material-symbols-outlined" style="font-size: 14px">record_voice_over</span>
                    我的回答
                  </div>
                  <div class="detail-content">
                    {{ detailCache[idx].user_answer || qa.user_answer || '（未记录）' }}
                  </div>
                </div>
                <div class="detail-block" v-if="detailCache[idx].reference_answer">
                  <div class="detail-label ref">
                    <span class="material-symbols-outlined" style="font-size: 14px">lightbulb</span>
                    参考答案
                  </div>
                  <div class="detail-content">{{ detailCache[idx].reference_answer }}</div>
                </div>
                <div class="detail-block" v-if="detailCache[idx].follow_ups && detailCache[idx].follow_ups.length">
                  <div class="detail-label">
                    <span class="material-symbols-outlined" style="font-size: 14px">forum</span>
                    追问记录
                  </div>
                  <div class="follow-up-list">
                    <div
                      v-for="(fu, fidx) in detailCache[idx].follow_ups"
                      :key="fidx"
                      class="follow-up-item"
                    >
                      <div class="fu-q">Q: {{ fu.question }}</div>
                      <div class="fu-a">A: {{ fu.answer || '（未回答）' }}</div>
                    </div>
                  </div>
                </div>
              </template>
            </div>
          </div>
        </div>
        <div v-else class="empty-state">
          <span class="material-symbols-outlined">inbox</span>
          <p>暂无面试记录</p>
        </div>
      </section>

      <!-- 底部操作 -->
      <section class="report-actions">
        <button class="btn btn-ghost" @click="router.push('/history')">
          <span class="material-symbols-outlined">history</span>
          查看历史
        </button>
        <button class="btn btn-primary" @click="router.push('/interview/config')">
          <span class="material-symbols-outlined">replay</span>
          再次模拟
        </button>
      </section>
    </div>

    <AppFooter />
  </div>
</template>

<style scoped>
.report-page {
  min-height: 100vh;
  background: var(--bg-base);
  padding-top: 80px;
}
.report-container {
  padding-top: 40px;
  padding-bottom: 64px;
}

/* ── 头部 ── */
.report-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 32px;
  margin-bottom: 40px;
  flex-wrap: wrap;
}
.header-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  border-radius: var(--radius-full);
  background: var(--primary-soft);
  border: 1px solid var(--border-primary);
  font-size: 12px;
  font-weight: 700;
  color: var(--primary-light);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 12px;
}
.report-title {
  font-size: 44px;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  margin-bottom: 10px;
}
.report-subtitle {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.7;
  max-width: 560px;
}
.header-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: var(--radius-full);
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}
.tag .material-symbols-outlined {
  font-size: 14px;
  color: var(--text-muted);
}
.tag-warning {
  background: rgba(245, 158, 11, 0.12);
  color: var(--warning);
  border-color: rgba(245, 158, 11, 0.3);
}
.tag-warning .material-symbols-outlined {
  color: var(--warning);
}
.tag-accent {
  background: rgba(16, 185, 129, 0.12);
  color: var(--accent);
  border-color: rgba(16, 185, 129, 0.3);
}
.tag-accent .material-symbols-outlined {
  color: var(--accent);
}

/* ── 评分 + 雷达 ── */
.score-grid {
  display: grid;
  grid-template-columns: 5fr 7fr;
  gap: 24px;
  margin-bottom: 64px;
}
.card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xl);
  padding: 28px;
}
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 20px;
}
.card-title .material-symbols-outlined {
  font-size: 18px;
  color: var(--primary-light);
}

.score-card {
  display: flex;
  flex-direction: column;
  align-items: center;
}
.ring-wrap {
  position: relative;
  width: 280px;
  height: 280px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ring-svg {
  display: block;
}
.ring-progress {
  transition: stroke-dashoffset 1.6s cubic-bezier(0.4, 0, 0.2, 1);
}
.ring-center {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.ring-score {
  font-size: 72px;
  font-weight: 800;
  font-family: var(--font-mono);
  line-height: 1;
  letter-spacing: -0.04em;
}
.ring-label {
  font-size: 13px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-top: 4px;
  font-weight: 600;
}
.rating-badge {
  margin-top: 10px;
  padding: 4px 14px;
  border-radius: var(--radius-full);
  font-size: 12px;
  font-weight: 700;
  border: 1px solid transparent;
}
.rating-excellent {
  background: rgba(16, 185, 129, 0.12);
  color: var(--accent);
  border-color: rgba(16, 185, 129, 0.3);
}
.rating-good {
  background: rgba(99, 102, 241, 0.12);
  color: var(--primary-light);
  border-color: var(--border-primary);
}
.rating-need {
  background: rgba(245, 158, 11, 0.12);
  color: var(--warning);
  border-color: rgba(245, 158, 11, 0.3);
}
.score-summary {
  margin-top: 20px;
  font-size: 13px;
  line-height: 1.7;
  color: var(--text-secondary);
  text-align: center;
}

.radar-card {
  display: flex;
  flex-direction: column;
}
.radar-chart {
  flex: 1;
  width: 100%;
  min-height: 360px;
}
.radar-legend {
  display: flex;
  justify-content: center;
  gap: 24px;
  margin-top: 12px;
}
.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: 600;
}
.legend-line {
  display: inline-block;
  width: 24px;
  height: 3px;
  border-radius: 2px;
}
.legend-line.dashed {
  background: repeating-linear-gradient(90deg, #F59E0B 0 6px, transparent 6px 10px) !important;
}

/* ── 区块标题 ── */
.section-block {
  margin-bottom: 64px;
}
.section-head {
  margin-bottom: 28px;
}
.section-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 26px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 6px;
  letter-spacing: -0.01em;
}
.section-title .material-symbols-outlined {
  font-size: 26px;
  color: var(--primary-light);
}
.section-desc {
  font-size: 14px;
  color: var(--text-secondary);
}

/* ── 能力维度 ── */
.dim-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}
.dim-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 22px;
  transition: var(--transition);
}
.dim-card:hover {
  border-color: var(--border-primary);
  transform: translateY(-2px);
  box-shadow: var(--shadow-card);
}
.dim-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 14px;
}
.dim-name {
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary);
}
.dim-score {
  font-family: var(--font-mono);
  font-size: 22px;
  font-weight: 800;
  color: var(--primary-light);
}
.dim-bar {
  height: 8px;
  background: var(--bg-deep);
  border-radius: var(--radius-full);
  overflow: hidden;
}
.dim-fill {
  height: 100%;
  background: var(--gradient-primary);
  border-radius: var(--radius-full);
  transition: width 1.2s cubic-bezier(0.4, 0, 0.2, 1);
}
.dim-desc {
  margin-top: 12px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-secondary);
}

/* ── 薄弱点 ── */
.wp-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}
.wp-card {
  position: relative;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-left: 4px solid var(--wp-color);
  border-radius: var(--radius-lg);
  padding: 24px;
  transition: var(--transition);
}
.wp-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-card);
}
.wp-priority {
  display: inline-block;
  padding: 3px 10px;
  border-radius: var(--radius-full);
  font-size: 11px;
  font-weight: 700;
  background: color-mix(in srgb, var(--wp-color) 12%, transparent);
  color: var(--wp-color);
  margin-bottom: 12px;
  letter-spacing: 0.05em;
}
.wp-title {
  font-size: 17px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.wp-desc {
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-secondary);
  margin-bottom: 14px;
}
.wp-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  font-size: 12px;
  color: var(--text-muted);
}
.wp-time {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.wp-btn {
  width: 100%;
  height: 40px;
  font-size: 13px;
}

.empty-state {
  text-align: center;
  padding: 48px 20px;
  background: var(--bg-surface);
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-lg);
  color: var(--text-muted);
}
.empty-state .material-symbols-outlined {
  font-size: 40px;
  margin-bottom: 8px;
  display: block;
}
.empty-state p {
  font-size: 14px;
}

/* ── 面试详情 ── */
.qa-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.qa-item {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  overflow: hidden;
  transition: var(--transition);
}
.qa-item.expanded {
  border-color: var(--border-primary);
  box-shadow: var(--shadow-card);
}
.qa-summary {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 18px 20px;
  cursor: pointer;
  transition: var(--transition);
}
.qa-summary:hover {
  background: var(--bg-hover);
}
.qa-num {
  font-family: var(--font-mono);
  font-size: 18px;
  font-weight: 800;
  background: var(--gradient-text);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  flex-shrink: 0;
  width: 40px;
  text-align: center;
}
.qa-info {
  flex: 1;
  min-width: 0;
}
.qa-question {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  line-height: 1.5;
  margin-bottom: 6px;
}
.qa-feedback {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.qa-score {
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  background: var(--primary-soft);
  color: var(--primary-light);
  flex-shrink: 0;
}
.qa-feedback-text {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.5;
}
.qa-arrow {
  color: var(--text-muted);
  transition: transform 0.3s;
  flex-shrink: 0;
}
.qa-item.expanded .qa-arrow {
  transform: rotate(180deg);
}

.qa-detail {
  padding: 0 20px 20px 76px;
  border-top: 1px solid var(--border);
  margin-top: 0;
  padding-top: 20px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.detail-loading {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 16px 0;
  color: var(--text-muted);
  font-size: 13px;
}
.detail-block {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.detail-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}
.detail-label.ref {
  color: var(--accent);
}
.detail-content {
  font-size: 14px;
  line-height: 1.7;
  color: var(--text-primary);
  background: var(--bg-deep);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px 16px;
  white-space: pre-wrap;
  word-break: break-word;
}
.follow-up-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.follow-up-item {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px 14px;
}
.fu-q,
.fu-a {
  font-size: 13px;
  line-height: 1.6;
}
.fu-q {
  color: var(--primary-light);
  font-weight: 600;
  margin-bottom: 6px;
}
.fu-a {
  color: var(--text-secondary);
}

/* ── 底部操作 ── */
.report-actions {
  display: flex;
  justify-content: center;
  gap: 14px;
  padding: 24px 0 8px;
}
.report-actions .btn {
  height: 46px;
  padding: 0 28px;
  font-size: 14px;
}

/* ── 响应式 ── */
@media (max-width: 1024px) {
  .score-grid {
    grid-template-columns: 1fr;
  }
  .dim-grid,
  .wp-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
@media (max-width: 640px) {
  .report-page {
    padding-top: 70px;
  }
  .report-title {
    font-size: 32px;
  }
  .dim-grid,
  .wp-grid {
    grid-template-columns: 1fr;
  }
  .qa-summary {
    padding: 14px 16px;
    gap: 10px;
  }
  .qa-detail {
    padding-left: 56px;
    padding-right: 16px;
  }
  .ring-wrap {
    width: 240px;
    height: 240px;
  }
  .ring-score {
    font-size: 56px;
  }
}
</style>
