<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { getAbilityRadar, getTrend, getWeaknessCloud } from '@/api'

const trendChartRef = ref(null)
const radarChartRef = ref(null)
let trendChart = null
let radarChart = null
const weaknessWords = ref([])
const hasTrend = ref(false)
const hasRadar = ref(false)

onMounted(() => {
  initTrendChart()
  initRadarChart()
  fetchAllData()
})

onBeforeUnmount(() => {
  trendChart?.dispose()
  radarChart?.dispose()
})

function initTrendChart() {
  if (!trendChartRef.value) return
  trendChart = echarts.init(trendChartRef.value)
}

function initRadarChart() {
  if (!radarChartRef.value) return
  radarChart = echarts.init(radarChartRef.value)
}

function buildTrendOption(dates, scores) {
  return {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(30,30,30,0.92)',
      borderColor: 'transparent',
      textStyle: { color: '#fff', fontSize: 13 },
      padding: [10, 14],
    },
    grid: { top: 20, left: 12, right: 24, bottom: 12, containLabel: true },
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: false,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: 'var(--text-secondary)', fontSize: 11 },
    },
    yAxis: {
      type: 'value',
      min: Math.max(0, Math.min(...scores) - 15),
      max: 100,
      splitNumber: 4,
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: 'rgba(0,0,0,0.05)', type: 'dashed' } },
      axisLabel: { color: 'var(--text-secondary)', fontSize: 11 },
    },
    series: [
      {
        data: scores,
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 9,
        lineStyle: { color: '#4a7c59', width: 3, shadowBlur: 8, shadowColor: 'rgba(74,124,89,0.25)' },
        itemStyle: {
          color: '#4a7c59',
          borderColor: '#fff',
          borderWidth: 2.5,
          shadowBlur: 6,
          shadowColor: 'rgba(74,124,89,0.25)',
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(74,124,89,0.18)' },
            { offset: 1, color: 'rgba(74,124,89,0.02)' },
          ]),
        },
        markLine: {
          silent: true,
          data: [{ type: 'average', name: '均值' }],
          lineStyle: { color: 'rgba(0,0,0,0.15)', type: 'dashed' },
          label: { color: 'var(--text-secondary)', fontSize: 11 },
        },
      },
    ],
  }
}

function buildRadarOption(dimensions, scores) {
  return {
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(30,30,30,0.92)',
      borderColor: 'transparent',
      textStyle: { color: '#fff', fontSize: 13 },
      padding: [10, 14],
    },
    legend: {
      bottom: 0,
      data: ['当前水平'],
      textStyle: { color: 'var(--text-secondary)', fontSize: 12 },
      itemWidth: 10,
      itemHeight: 10,
      itemGap: 24,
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
        data: [
          {
            value: scores, name: '当前水平',
            symbol: 'circle',
            symbolSize: 8,
            lineStyle: { color: '#4a7c59', width: 2.5, shadowBlur: 8, shadowColor: 'rgba(74,124,89,0.3)' },
            itemStyle: { color: '#4a7c59', borderColor: '#fff', borderWidth: 2, shadowBlur: 6, shadowColor: 'rgba(74,124,89,0.25)' },
            areaStyle: {
              color: new echarts.graphic.RadialGradient(0.5, 0.5, 0.8, [
                { offset: 0, color: 'rgba(74,124,89,0.22)' },
                { offset: 1, color: 'rgba(74,124,89,0.04)' },
              ]),
            },
          },
        ],
      },
    ],
  }
}

function fetchAllData() {
  getTrend().then((res) => {
    const data = res.data || {}
    if (data.dates?.length && data.scores?.length) {
      hasTrend.value = true
      trendChart?.setOption(buildTrendOption(data.dates, data.scores))
    }
  }).catch(() => {})

  getAbilityRadar().then((res) => {
    const data = res.data || {}
    if (data.dimensions?.length && data.scores?.length) {
      hasRadar.value = true
      radarChart?.setOption(buildRadarOption(data.dimensions, data.scores))
    }
  }).catch(() => {})

  getWeaknessCloud().then((res) => {
    weaknessWords.value = (res.data?.items || []).map((item) => ({
      name: item.name,
      size: Math.min(34, 14 + item.value * 4),
    }))
  }).catch(() => {})
}

const weaknessSummary = computed(() => weaknessWords.value.slice(0, 6))
</script>

<template>
  <div class="analysis-page">
    <TopNav />
    <main class="analysis-main">
      <header class="page-head">
        <div>
          <div class="eyebrow">数据看板</div>
          <h1>成长分析</h1>
          <p>趋势图、能力画像和短板词云都已接上真实数据。</p>
        </div>
      </header>

      <section class="grid">
        <article class="panel wide">
          <div class="panel-head">
            <h3>面试评分趋势</h3>
            <span>最近 7 次有效记录</span>
          </div>
          <div ref="trendChartRef" class="chart"></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <h3>多维能力画像</h3>
            <span>与参考均值对比</span>
          </div>
          <div ref="radarChartRef" class="chart chart--large"></div>
        </article>

        <article class="panel">
          <div class="panel-head">
            <h3>薄弱点</h3>
            <span>自动汇总</span>
          </div>
          <div class="cloud">
            <span v-for="word in weaknessSummary" :key="word.name" class="cloud-word" :style="{ fontSize: `${word.size}px` }">
              {{ word.name }}
            </span>
          </div>
        </article>
      </section>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.analysis-page { min-height: 100vh; background: var(--bg-base); padding-top: 72px; }
.analysis-main { max-width: 1200px; margin: 0 auto; padding: 24px; }
.page-head { margin-bottom: 18px; }
.eyebrow { color: var(--primary); font-size: 12px; text-transform: uppercase; letter-spacing: .12em; font-weight: 700; }
.page-head h1 { font-size: 32px; color: var(--text-primary); margin-top: 8px; }
.page-head p { color: var(--text-secondary); margin-top: 8px; }
.grid { display: grid; grid-template-columns: 1.2fr .8fr; gap: 18px; }
.panel { padding: 20px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; box-shadow: var(--shadow-card); }
.wide { grid-column: 1 / -1; }
.panel-head { display: flex; justify-content: space-between; gap: 12px; align-items: center; margin-bottom: 14px; }
.panel-head h3 { font-size: 18px; color: var(--text-primary); }
.panel-head span { color: var(--text-secondary); font-size: 13px; }
.chart { width: 100%; height: 320px; }
.chart--large { height: 360px; }
.cloud { min-height: 220px; display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 14px; padding: 10px 0; }
.cloud-word { color: var(--primary); font-weight: 600; line-height: 1; white-space: nowrap; }
@media (max-width: 1024px) { .grid { grid-template-columns: 1fr; } }
</style>
