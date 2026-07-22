<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { createPayment } from '@/api'
import AppNav from '@/components/layout/AppNav.vue'
import AppFooter from '@/components/layout/AppFooter.vue'

const router = useRouter()
const userStore = useUserStore()

const billing = ref('monthly')

const plans = [
  {
    key: 'free',
    name: '免费版',
    icon: 'rocket_launch',
    desc: '适合初次体验的用户',
    monthly: 0,
    annual: 0,
    cta: '开始使用',
    ctaType: 'ghost',
    featured: false,
    features: [
      '3 次免费模拟面试',
      '基础维度评分',
      '历史记录（7 天）',
      '社区访问',
    ],
  },
  {
    key: 'pro',
    name: '专业版',
    icon: 'bolt',
    desc: '适合认真备考的开发者',
    monthly: 39,
    annual: 312,
    cta: '立即升级',
    ctaType: 'primary',
    featured: true,
    features: [
      '无限次模拟面试',
      '多维度深度评分',
      'AI 智能追问',
      '完整面试报告',
      '薄弱点分析',
      '优先客服支持',
    ],
  },
  {
    key: 'enterprise',
    name: '企业版',
    icon: 'corporate_fare',
    desc: '适合团队与企业的方案',
    monthly: 199,
    annual: 1909,
    cta: '联系销售',
    ctaType: 'ghost',
    featured: false,
    features: [
      '包含专业版全部功能',
      '团队管理后台',
      '定制题库',
      'API 接入',
      '专属客服',
      'SLA 保障',
    ],
  },
]

const faqs = [
  {
    q: '免费版和付费版有什么区别？',
    a: '免费版每月提供 3 次模拟面试与基础评分，历史记录保留 7 天；付费版支持无限次模拟、多维度深度评分、AI 追问与完整报告，帮助你精准定位每一次提升。',
  },
  {
    q: '可以随时升级或降级吗？',
    a: '可以。你可以随时升级到更高方案，降级则在当前周期结束后生效，年度订阅未使用部分按比例折算，无任何隐藏费用。',
  },
  {
    q: '年付和月付有什么差异？',
    a: '选择年度订阅可享受约 8 折优惠，相当于免费使用约 2.4 个月，适合长期备考的开发者；月付则更灵活，可随时调整。',
  },
  {
    q: '支持哪些支付方式？',
    a: '我们支持支付宝、微信支付以及企业对公转账，企业版可开具增值税专用发票，如有需要请联系销售团队。',
  },
  {
    q: '是否提供退款保障？',
    a: '购买后 7 天内未使用核心功能可申请无条件全额退款，让你的每一次尝试都无后顾之忧。',
  },
]

const activeFaq = ref('0')

function planPrice(plan) {
  if (plan.monthly === 0) {
    return { price: '0', unit: '/永久', sub: '免费开始使用' }
  }
  if (billing.value === 'annual') {
    const equiv = Math.round(plan.annual / 12)
    return {
      price: String(equiv),
      unit: '/月',
      sub: `年付 ¥${plan.annual} · 约 8 折`,
    }
  }
  return { price: String(plan.monthly), unit: '/月', sub: '按月付费，随时取消' }
}

const paying = ref(false)

async function handleCta(plan) {
  if (plan.key === 'free') {
    router.push(userStore.isLoggedIn ? '/interview/config' : '/register')
  } else if (plan.key === 'enterprise') {
    ElMessage.info('销售团队将在 1 个工作日内与您联系：sales@interviewpilot.cn')
  } else {
    if (!userStore.isLoggedIn) {
      router.push('/register')
      return
    }
    try {
      paying.value = true
      const amount = billing.value === 'annual' ? plan.annual : plan.monthly
      const subject = `面试助手专业版（${billing.value === 'annual' ? '年付' : '月付'}）`
      const res = await createPayment({ plan: plan.key, amount, subject })
      if (res.code === 0 && res.data?.pay_url) {
        window.open(res.data.pay_url, '_blank')
        ElMessage.success('订单已创建，请在支付宝页面完成支付。支付后前往「我的订单」查看状态。')
        router.push('/orders')
      } else {
        ElMessage.error(res.message || '创建订单失败')
      }
    } catch {
      ElMessage.error('创建订单失败，请稍后重试')
    } finally {
      paying.value = false
    }
  }
}
</script>

<template>
  <div class="pricing-page">
    <AppNav />

    <div class="page-bg">
      <div class="glow glow-1"></div>
      <div class="glow glow-2"></div>
      <div class="grid-overlay"></div>
    </div>

    <main class="page-wrap">
      <div class="container">
        <!-- Header -->
        <header class="page-header fade-in-up">
          <div class="header-badge">
            <span class="material-symbols-outlined" style="font-size: 14px">payments</span>
            <span>价格方案</span>
          </div>
          <h1 class="page-title">选择适合你的<span class="gradient-text">方案</span></h1>
          <p class="page-subtitle">从免费开始，随时升级</p>

          <!-- Billing Toggle -->
          <div class="billing-toggle">
            <button
              class="toggle-btn"
              :class="{ active: billing === 'monthly' }"
              @click="billing = 'monthly'"
            >月度</button>
            <button
              class="toggle-btn"
              :class="{ active: billing === 'annual' }"
              @click="billing = 'annual'"
            >
              年度
              <span class="save-badge">8折</span>
            </button>
          </div>
        </header>

        <!-- Plans -->
        <div class="plans-grid">
          <div
            v-for="(plan, i) in plans"
            :key="plan.key"
            class="plan-card fade-in-up"
            :class="[`stagger-${i + 1}`, { featured: plan.featured }]"
          >
            <div v-if="plan.featured" class="popular-badge">
              <span class="material-symbols-outlined" style="font-size: 14px">workspace_premium</span>
              最受欢迎
            </div>

            <div class="plan-icon" :class="{ featured: plan.featured }">
              <span class="material-symbols-outlined filled">{{ plan.icon }}</span>
            </div>

            <h3 class="plan-name">{{ plan.name }}</h3>
            <p class="plan-desc">{{ plan.desc }}</p>

            <div class="plan-price">
              <span class="currency">¥</span>
              <span class="price gradient-text">{{ planPrice(plan).price }}</span>
              <span class="unit">{{ planPrice(plan).unit }}</span>
            </div>
            <div class="price-sub">{{ planPrice(plan).sub }}</div>

            <button
              class="btn plan-cta"
              :class="plan.ctaType === 'primary' ? 'btn-primary' : 'btn-ghost'"
              :disabled="paying"
              @click="handleCta(plan)"
            >{{ paying && plan.key === 'pro' ? '创建订单中…' : plan.cta }}</button>

            <div class="features-divider"></div>

            <div class="plan-features">
              <div v-for="feat in plan.features" :key="feat" class="feature-item">
                <span class="material-symbols-outlined check">check_circle</span>
                <span>{{ feat }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- FAQ -->
        <section class="faq-section">
          <div class="section-header">
            <div class="header-badge">
              <span class="material-symbols-outlined" style="font-size: 14px">help</span>
              <span>常见问题</span>
            </div>
            <h2>还有疑问？</h2>
            <p>这里收录了用户最常问到的问题</p>
          </div>
          <div class="faq-wrap">
            <el-collapse v-model="activeFaq" accordion>
              <el-collapse-item
                v-for="(faq, i) in faqs"
                :key="i"
                :name="String(i)"
              >
                <template #title>
                  <span class="faq-q">{{ faq.q }}</span>
                </template>
                <p class="faq-a">{{ faq.a }}</p>
              </el-collapse-item>
            </el-collapse>
          </div>
        </section>
      </div>
    </main>

    <AppFooter />
  </div>
</template>

<style scoped>
.pricing-page {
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
  filter: blur(120px);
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
  top: 20%;
  right: -15%;
  width: 45%;
  height: 50%;
  background: radial-gradient(ellipse, var(--accent-glow), transparent 60%);
  animation-direction: reverse;
}
.grid-overlay {
  position: absolute;
  inset: 0;
  background-image: linear-gradient(rgba(255, 255, 255, 0.02) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.02) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: radial-gradient(ellipse at center, #000 30%, transparent 75%);
}

.page-wrap {
  position: relative;
  z-index: 1;
  padding-top: 72px;
  padding-bottom: 96px;
}

/* ── Header ── */
.page-header {
  text-align: center;
  margin-bottom: 56px;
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
  font-size: 48px;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  margin-bottom: 12px;
  line-height: 1.1;
}
.page-subtitle {
  font-size: 17px;
  color: var(--text-secondary);
  margin-bottom: 32px;
}

/* ── Billing Toggle ── */
.billing-toggle {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-full);
}
.toggle-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 22px;
  border-radius: var(--radius-full);
  background: transparent;
  border: none;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
}
.toggle-btn:hover {
  color: var(--text-primary);
}
.toggle-btn.active {
  background: var(--gradient-primary);
  color: #fff;
  box-shadow: 0 4px 14px rgba(99, 102, 241, 0.35);
}
.save-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: var(--radius-full);
  background: rgba(16, 185, 129, 0.18);
  color: var(--accent);
  font-size: 11px;
  font-weight: 700;
  border: 1px solid rgba(16, 185, 129, 0.3);
}
.toggle-btn.active .save-badge {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
  border-color: transparent;
}

/* ── Plans Grid ── */
.plans-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
  align-items: stretch;
}
.plan-card {
  position: relative;
  display: flex;
  flex-direction: column;
  padding: 36px 32px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xl);
  transition: var(--transition);
}
.plan-card:hover {
  transform: translateY(-4px);
  border-color: var(--border-strong);
  box-shadow: var(--shadow-lg);
}
.plan-card.featured {
  background: var(--bg-elevated);
  border-color: var(--border-primary);
  box-shadow: 0 0 0 1px var(--border-primary), 0 0 48px var(--primary-glow);
}
.plan-card.featured:hover {
  transform: translateY(-4px);
  box-shadow: 0 0 0 1px var(--primary), 0 12px 48px var(--primary-glow);
}

.popular-badge {
  position: absolute;
  top: -13px;
  left: 50%;
  transform: translateX(-50%);
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 16px;
  border-radius: var(--radius-full);
  background: var(--gradient-primary);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.45);
  white-space: nowrap;
}

.plan-icon {
  width: 56px;
  height: 56px;
  border-radius: var(--radius-md);
  background: var(--primary-soft);
  border: 1px solid var(--border-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 20px;
}
.plan-icon .material-symbols-outlined {
  font-size: 28px;
  color: var(--primary-light);
}
.plan-icon.featured {
  background: var(--gradient-primary);
  border-color: transparent;
  box-shadow: 0 8px 24px rgba(99, 102, 241, 0.4);
}
.plan-icon.featured .material-symbols-outlined {
  color: #fff;
}

.plan-name {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 6px;
}
.plan-desc {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 24px;
}

.plan-price {
  display: flex;
  align-items: baseline;
  gap: 2px;
  margin-bottom: 6px;
}
.currency {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-secondary);
}
.price {
  font-size: 52px;
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.03em;
  font-family: var(--font-mono);
}
.unit {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-left: 4px;
}
.price-sub {
  font-size: 13px;
  color: var(--text-muted);
  min-height: 20px;
  margin-bottom: 24px;
}

.plan-cta {
  width: 100%;
  height: 48px;
  font-size: 15px;
  font-weight: 700;
}

.features-divider {
  height: 1px;
  background: var(--border);
  margin: 28px 0 20px;
}

.plan-features {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.feature-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.5;
}
.feature-item .check {
  font-size: 19px;
  color: var(--accent);
  flex-shrink: 0;
  margin-top: 1px;
}

/* ── FAQ ── */
.faq-section {
  padding-top: 96px;
}
.section-header {
  text-align: center;
  margin-bottom: 40px;
}
.section-header h2 {
  font-size: 36px;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  margin-bottom: 10px;
}
.section-header p {
  font-size: 16px;
  color: var(--text-secondary);
}
.faq-wrap {
  max-width: 820px;
  margin: 0 auto;
}

:deep(.el-collapse) {
  border: none;
}
:deep(.el-collapse-item) {
  margin-bottom: 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--bg-surface);
  transition: var(--transition);
}
:deep(.el-collapse-item:hover) {
  border-color: var(--border-strong);
}
:deep(.el-collapse-item__header) {
  background: transparent;
  border-bottom: none;
  color: var(--text-primary);
  font-size: 15px;
  font-weight: 600;
  padding: 0 22px;
  height: 58px;
  line-height: 1.4;
}
:deep(.el-collapse-item__header:hover) {
  background: var(--bg-hover);
}
:deep(.el-collapse-item__wrap) {
  background: transparent;
  border-bottom: none;
}
:deep(.el-collapse-item__content) {
  padding: 4px 22px 22px;
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.7;
}
:deep(.el-collapse-item__arrow) {
  color: var(--text-muted);
}
.faq-q {
  flex: 1;
}
.faq-a {
  margin: 0;
}

/* ── Responsive ── */
@media (max-width: 1024px) {
  .plans-grid {
    grid-template-columns: 1fr;
    max-width: 480px;
    margin: 0 auto;
  }
  .plan-card.featured {
    order: -1;
  }
}
@media (max-width: 640px) {
  .page-title {
    font-size: 34px;
  }
  .page-subtitle {
    font-size: 15px;
  }
  .price {
    font-size: 44px;
  }
  .plan-card {
    padding: 28px 22px;
  }
  .section-header h2 {
    font-size: 28px;
  }
  .toggle-btn {
    padding: 8px 18px;
    font-size: 13px;
  }
}
</style>
