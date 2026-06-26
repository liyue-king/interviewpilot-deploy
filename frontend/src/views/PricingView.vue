<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { CircleCheck, ArrowDown } from '@element-plus/icons-vue'
import { ElMessage, ElNotification } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { createPayment, getSandboxUser } from '@/api'

const router = useRouter()
const userStore = useUserStore()
const isYearly = ref(false)
const sandboxUser = ref(null)
const loadingSandbox = ref(false)
const payingPlan = ref(null)

const plans = [
  {
    name: '基础版',
    priceMonthly: '¥0',
    priceYearly: '¥0',
    period: '/ 月',
    desc: '适合个人入门，体验核心功能',
    features: [
      '支持 3 个项目',
      '基础数据分析',
      '社区支持',
    ],
    cta: '免费开始',
    ctaClass: '',
    planType: 'basic',
  },
  {
    name: '专业版',
    priceMonthly: '¥49',
    priceYearly: '¥399',
    period: '/ 月',
    desc: '为团队和专业人士打造，提升效率',
    featured: true,
    features: [
      '支持 20 个项目',
      'AI 智能分析',
      '高级协作工具',
      '专属客服支持',
    ],
    cta: '立即订阅',
    ctaClass: 'pro',
    badge: '推荐',
    planType: 'pro',
  },
  {
    name: '企业版',
    priceMonthly: '定制',
    priceYearly: '定制',
    period: '/ 年',
    desc: '满足企业级需求，提供全方位解决方案',
    features: [
      '无限项目数',
      '私有化部署',
      'API 接口',
      '专属客户经理',
    ],
    cta: '联系我们',
    ctaClass: '',
    planType: 'enterprise',
  },
]

function toggleBilling() {
  isYearly.value = !isYearly.value
}

async function handlePlanClick(plan) {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }

  if (plan.planType === 'enterprise') {
    ElMessage.info('企业版请联系销售')
    return
  }

  if (plan.planType === 'basic') {
    ElMessage.success('已切换到免费版，可正常使用')
    return
  }

  try {
    payingPlan.value = plan.planType
    const amount = isYearly.value ? (plan.planType === 'pro' ? 399 : 0) : (plan.planType === 'pro' ? 49 : 0)
    const res = await createPayment({ plan: plan.planType, amount, subject: plan.name })
    if (res.code === 0 && res.data && res.data.pay_url) {
      window.open(res.data.pay_url, '_blank')
      ElNotification({
        title: '支付已发起',
        message: '请在新打开的页面中完成支付，支付成功后自动开通',
        type: 'info',
        duration: 5000,
      })
    } else {
      ElMessage.error(res.message || '支付失败，请稍后重试')
    }
  } catch (err) {
    ElMessage.error(err.message || '网络异常，请检查连接')
  } finally {
    payingPlan.value = null
  }
}

onMounted(async () => {
  try {
    loadingSandbox.value = true
    const res = await getSandboxUser()
    if (res.code === 0 && res.data) {
      sandboxUser.value = res.data
    }
  } catch {
    // optional
  } finally {
    loadingSandbox.value = false
  }
})
</script>

<template>
  <div class="pricing-page">
    <TopNav />
    <main class="pricing-main">
      <header class="pricing-hero">
        <h1 class="pricing-title">选择适合您的套餐</h1>
        <p class="pricing-desc">
          无论您是个人开发者还是大型企业，我们都有合适的方案。享受 AI 带来的智能体验。
        </p>
        <div class="billing-toggle">
          <span :class="{ 'text-on-surface': !isYearly }">月付</span>
          <div class="toggle-track" :class="{ checked: isYearly }" @click="toggleBilling">
            <div class="toggle-dot"></div>
          </div>
          <span :class="{ 'text-on-surface': isYearly }">年付</span>
          <span class="save-badge" v-if="isYearly">省 20%</span>
        </div>
      </header>

      <div class="plans-grid">
        <div
          v-for="plan in plans"
          :key="plan.name"
          class="plan-card"
          :class="{ 'plan-card--featured': plan.featured }"
        >
          <div v-if="plan.badge" class="featured-badge">{{ plan.badge }}</div>

          <div class="plan-header">
            <h3 class="plan-name">{{ plan.name }}</h3>
            <div class="plan-price">
              <span class="price-value">{{ isYearly ? plan.priceYearly : plan.priceMonthly }}</span>
              <span class="price-period">{{ plan.period }}</span>
            </div>
            <p class="plan-desc">{{ plan.desc }}</p>
          </div>

          <ul class="plan-features">
            <li v-for="(feat, i) in plan.features" :key="i" class="feature-item">
              <el-icon class="filled" color="#4a7c59"><CircleCheck /></el-icon>
              <span>{{ feat }}</span>
            </li>
          </ul>

          <el-button
            :class="['plan-cta', plan.ctaClass]"
            size="large"
            round
            :loading="payingPlan === plan.planType"
            @click="handlePlanClick(plan)"
          >
            {{ plan.cta }}
          </el-button>
        </div>
      </div>

      <section class="faq-section">
        <h2 class="faq-title">常见 FAQ</h2>
        <div class="faq-list">
          <details class="faq-item glass-panel-hover">
            <summary class="faq-question">
              如何取消订阅？
              <el-icon><ArrowDown /></el-icon>
            </summary>
            <div class="faq-answer">
              您可以在账户设置中随时取消订阅，取消后不会产生额外费用，当前周期结束后将不再续费。
            </div>
          </details>
          <details class="faq-item glass-panel-hover">
            <summary class="faq-question">
              年付套餐有哪些优惠？
              <el-icon><ArrowDown /></el-icon>
            </summary>
            <div class="faq-answer">
              年付套餐相比月付可节省 20% 的费用，适合长期使用，且享受同等权益。
            </div>
          </details>
          <details class="faq-item glass-panel-hover">
            <summary class="faq-question">
              是否支持试用？
              <el-icon><ArrowDown /></el-icon>
            </summary>
            <div class="faq-answer">
              我们提供 7 天免费试用，您可以体验全部功能，满意后再订阅。
            </div>
          </details>
        </div>
      </section>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.pricing-page {
  min-height: 100vh;
  background: var(--bg-base);
  padding-top: 72px;
  padding-bottom: 48px;
}

.pricing-main {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 24px;
}

.pricing-hero {
  text-align: center;
  margin-bottom: 64px;
}

.pricing-title {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 12px;
}

.pricing-desc {
  font-size: 15px;
  color: var(--text-secondary);
  max-width: 560px;
  margin: 0 auto 32px;
  line-height: 1.6;
}

.billing-toggle {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 4px 6px;
  margin-bottom: 16px;
}

.billing-toggle > span {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
  padding: 0 12px;
}

.toggle-track {
  width: 48px;
  height: 28px;
  background: var(--border);
  border-radius: 999px;
  padding: 3px;
  cursor: pointer;
}

.toggle-track.checked {
  background: var(--primary);
}

.toggle-dot {
  width: 22px;
  height: 22px;
  background: white;
  border-radius: 50%;
  transition: transform 0.3s;
}

.toggle-track.checked .toggle-dot {
  transform: translateX(20px);
}

.save-badge {
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--primary-light);
  color: var(--primary);
  font-size: 12px;
  font-weight: 600;
}

.plans-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
  align-items: stretch;
  margin-bottom: 80px;
}

.plan-card {
  padding: 28px;
  border-radius: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  position: relative;
}

.plan-card--featured {
  border-color: var(--primary);
  border-width: 2px;
}

.featured-badge {
  position: absolute;
  top: -12px;
  left: 50%;
  transform: translateX(-50%);
  background: var(--primary);
  color: white;
  padding: 3px 16px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}

.plan-header {
  margin-bottom: 24px;
}

.plan-name {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.plan-price {
  display: flex;
  align-items: baseline;
  gap: 4px;
  margin-bottom: 4px;
}

.price-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1;
}

.price-period {
  font-size: 14px;
  color: var(--text-secondary);
}

.plan-desc {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.5;
}

.plan-features {
  list-style: none;
  flex: 1;
  margin-bottom: 28px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feature-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.4;
}

.plan-cta {
  width: 100%;
  height: 40px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  font-family: inherit;
  border: 2px solid var(--primary);
  color: var(--primary);
  background: transparent;
}

.plan-cta.pro {
  background: var(--primary);
  color: white;
  border-color: var(--primary);
}

.plan-cta.team {
  background: var(--accent);
  color: white;
  border-color: var(--accent);
}

.faq-section {
  max-width: 700px;
  margin: 0 auto;
}

.faq-title {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
  text-align: center;
  margin-bottom: 32px;
}

.faq-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.faq-item {
  border-radius: 8px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
}

.faq-question {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  cursor: pointer;
  background: transparent;
  border: none;
  width: 100%;
  text-align: left;
  font-family: inherit;
}

.faq-question::-webkit-details-marker {
  display: none;
}

.faq-answer {
  padding: 0 20px 16px;
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.7;
}

@media (max-width: 1024px) {
  .plans-grid {
    grid-template-columns: 1fr;
    max-width: 420px;
    margin-left: auto;
    margin-right: auto;
  }
}
</style>
