<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { getInterviewerProfiles } from '@/api'

const router = useRouter()
const userStore = useUserStore()
const profiles = ref([])
const isLoggedIn = computed(() => userStore.isLoggedIn)
const showMenu = ref(false)

onMounted(() => {
  getInterviewerProfiles().then((res) => {
    profiles.value = res.data || []
  }).catch(() => {})
})

function handleClickOutside(e) {
  if (showMenu.value && !e.target.closest('.user-avatar')) {
    showMenu.value = false
  }
}
onMounted(() => document.addEventListener('click', handleClickOutside))
onUnmounted(() => document.removeEventListener('click', handleClickOutside))

function goToLogin() { router.push('/login') }
function goToRegister() { router.push('/register') }
function goToDashboard() { router.push('/dashboard') }
function goToInterview() { router.push('/interview/config') }
function handleLogout() {
  userStore.clearAuth()
  showMenu.value = false
  router.push('/')
}

</script>

<template>
  <div class="home-page">
    <!-- Navigation -->
    <nav class="home-nav">
      <div class="nav-inner">
        <router-link to="/" class="nav-brand">
          <span class="material-symbols-outlined filled" style="color: var(--primary); font-size: 28px;">eco</span>
          <span class="brand-text">InterviewPilot</span>
        </router-link>
        <div class="nav-links">
          <router-link to="/" class="nav-link">首页</router-link>
          <router-link to="/pricing" class="nav-link">价格</router-link>
          <router-link to="/analysis" class="nav-link">关于</router-link>
        </div>
        <div class="nav-actions" v-if="isLoggedIn">
          <span v-if="userStore.isMember" class="member-badge">
            <span class="material-symbols-outlined" style="font-size:16px;">verified_user</span>
            会员
          </span>
          <div class="user-avatar" @click="showMenu = !showMenu">
            {{ userStore.username?.charAt(0)?.toUpperCase() || 'U' }}
            <div v-if="showMenu" class="user-dropdown" @click.stop>
              <div class="dropdown-header">
                <span class="dropdown-name">{{ userStore.username }}</span>
                <span class="dropdown-email">{{ userStore.email }}</span>
              </div>
              <div class="dropdown-menu">
                <button class="dropdown-item" @click="goToDashboard">
                  <span class="material-symbols-outlined">dashboard</span> 控制台
                </button>
                <button class="dropdown-item" @click="goToInterview">
                  <span class="material-symbols-outlined">play_circle</span> 开始面试
                </button>
                <button class="dropdown-item dropdown-item--danger" @click="handleLogout">
                  <span class="material-symbols-outlined">logout</span> 退出登录
                </button>
              </div>
            </div>
          </div>
        </div>
        <div class="nav-actions" v-else>
          <button class="nav-link nav-link--login" @click="goToLogin">登录</button>
          <el-button type="primary" class="cta-btn" @click="goToRegister">
            免费开始
          </el-button>
        </div>
      </div>
    </nav>

    <!-- Hero Section -->
    <section class="hero">
      <div class="hero-inner">
        <div class="hero-content">
          <div class="badge">
            <span class="material-symbols-outlined filled" style="font-size: 14px; color: var(--primary);">eco</span>
            <span>AI 驱动的面试模拟训练</span>
          </div>
          <h1 class="hero-title">
            让每一次面试，都成为通往 <span class="text-primary">offer</span> 的阶梯
          </h1>
          <p class="hero-desc">
            基于大语言模型的实时反馈系统，覆盖 Java、Python、前端等主流技术栈。助你掌握技术沟通艺术，获得个性化提升路径。
          </p>
          <div class="hero-actions">
            <el-button type="primary" class="hero-btn" size="large" @click="$router.push(isLoggedIn ? '/dashboard' : '/register')">
              {{ isLoggedIn ? '进入控制台' : '立即免费开始' }}
            </el-button>
            <el-button class="hero-btn hero-btn--ghost" size="large">
              查看演示
            </el-button>
          </div>
          <div class="trust-row">
            <span>深受顶尖工程师信任</span>
            <div class="trust-logos">
              <span class="trust-logo">Google</span>
              <span class="trust-logo">Microsoft</span>
              <span class="trust-logo">Stripe</span>
              <span class="trust-logo">Meta</span>
            </div>
          </div>
        </div>
        <div class="hero-visual">
          <div class="hero-image-wrapper">
            <div class="hero-image-placeholder">
              <span class="material-symbols-outlined filled" style="font-size: 64px; color: var(--primary);">video_call</span>
              <p class="hero-img-caption">AI 面试官交互场景</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Features Grid -->
    <section class="features">
      <div class="features-inner">
        <div class="section-header">
          <h2>掌握核心技能</h2>
          <p>我们的功能旨在结合传统的专注练习与现代机器学习的强大力量。</p>
        </div>
        <div class="feature-grid">
          <div class="feature-card">
            <div class="feature-icon" style="background: var(--primary-light); color: var(--primary);">
              <span class="material-symbols-outlined filled">mic</span>
            </div>
            <h3>语音模拟面试</h3>
            <p>通过语音响应式 AI 模拟高压面试场景，难度会根据你的表现实时调整。</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon" style="background: var(--primary-light); color: var(--primary);">
              <span class="material-symbols-outlined filled">analytics</span>
            </div>
            <h3>智能能力评估</h3>
            <p>基于深度分析，全面拆解你的沟通能力、技术准确性和肢体语言表现。</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon" style="background: var(--primary-light); color: var(--primary);">
              <span class="material-symbols-outlined filled">target</span>
            </div>
            <h3>薄弱点精准打击</h3>
            <p>根据你的弱项定制专属课程，确保你的精力花在对求职最关键的地方。</p>
          </div>
        </div>
      </div>
    </section>

    <!-- How It Works -->
    <section class="how-it-works">
      <div class="section-header">
        <h2>你的卓越之路</h2>
      </div>
      <div class="steps-grid">
        <div class="step-card" v-for="(step, i) in steps" :key="i">
          <div class="step-number">{{ step.num }}</div>
          <h4>{{ step.title }}</h4>
          <p>{{ step.desc }}</p>
        </div>
      </div>
    </section>

    <!-- Testimonials -->
    <section class="testimonials">
      <div class="features-inner">
        <div class="testimonial-grid">
          <div class="testimonial-card" v-for="(t, i) in testimonials" :key="i">
            <div class="stars">
              <span class="material-symbols-outlined filled" style="color: var(--primary); font-size: 18px;">star</span>
              <span class="material-symbols-outlined filled" style="color: var(--primary); font-size: 18px;">star</span>
              <span class="material-symbols-outlined filled" style="color: var(--primary); font-size: 18px;">star</span>
              <span class="material-symbols-outlined filled" style="color: var(--primary); font-size: 18px;">star</span>
              <span class="material-symbols-outlined filled" style="color: var(--primary); font-size: 18px;">star</span>
            </div>
            <p class="testimonial-text">"{{ t.text }}"</p>
            <div class="testimonial-author">
              <div class="author-avatar">{{ t.initial }}</div>
              <div>
                <p class="author-name">{{ t.name }}</p>
                <p class="author-role">{{ t.role }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- CTA -->
    <section class="cta-section">
      <div class="cta-card">
        <h2>准备好迎接下一场面试了吗？</h2>
        <p>加入 50,000+ 名开发者的行列，使用 InterviewPilot 在顶尖科技公司赢得理想职位。</p>
        <el-button type="primary" class="cta-btn-large" size="large" @click="$router.push(isLoggedIn ? '/dashboard' : '/register')">
          {{ isLoggedIn ? '进入控制台' : '立即开启免费训练' }}
        </el-button>
        <p class="cta-note">{{ isLoggedIn ? '持续练习，持续进步' : '无需绑定信用卡 · 包含 3 次免费模拟' }}</p>
      </div>
    </section>

    <!-- Footer -->
    <SiteFooter />
  </div>
</template>

<script>
export default {
  data() {
    return {
      steps: [
        { num: '1', title: '完善资料', desc: '输入你的目标职位和经验等级，开启定制化体验。' },
        { num: '2', title: '每日训练', desc: '每日 15 分钟专项练习，快速提升核心技术竞争力。' },
        { num: '3', title: '全真模拟', desc: '进行 45 分钟深度模拟，完全还原真实面试的强度。' },
        { num: '4', title: '面试复盘', desc: '多维度分析成长曲线，在准备充分后获得申请"绿灯"。' },
      ],
      testimonials: [
        { text: 'InterviewPilot 彻底改变了我的准备方式。关于沟通清晰度的反馈帮我拿到了 Google 高级职位的 offer。', name: 'Sarah Jenkins', role: 'L5 软件工程师 @ Google', initial: 'S' },
        { text: 'AI 模拟面试精准得惊人。它问的问题和我后来在 Stripe 面试中遇到的一模一样，绝对物超所值。', name: 'Marcus Thorne', role: '主任工程师 @ Stripe', initial: 'M' },
        { text: '终于有工具关注技术沟通的细节，而不仅仅是盲目刷 LeetCode 题目了。这对职业发展非常重要。', name: 'Aria Chen', role: '产品经理 @ Airbnb', initial: 'A' },
      ],
    }
  },
}
</script>

<style scoped>
.home-page {
  min-height: 100vh;
  background: var(--bg-base);
}

/* ── Nav ── */
.home-nav {
  position: sticky;
  top: 0;
  z-index: 100;
  background: #FFFFFF;
  border-bottom: 1px solid var(--border);
}

.nav-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
}

.nav-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
  color: var(--primary);
  font-weight: 700;
  font-size: 24px;
  letter-spacing: -0.02em;
}

.brand-text {
  color: var(--primary);
}

.nav-links {
  display: flex;
  gap: 24px;
}

.nav-link {
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 16px;
  font-weight: 500;
  transition: color 0.2s;
  background: none;
  border: none;
  cursor: pointer;
  font-family: inherit;
}

.nav-link:hover {
  color: var(--primary);
}

.nav-link--login {
  color: var(--primary) !important;
  font-weight: 600;
}

.member-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  background: linear-gradient(135deg, #d4a574, #c4944a);
  color: #fff;
  cursor: default;
}

.user-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 16px;
  color: #fff;
  cursor: pointer;
  border: 2px solid transparent;
  position: relative;
  transition: border-color 0.2s;
}

.user-avatar:hover { border-color: var(--primary-dark); }

.user-dropdown {
  position: absolute;
  top: 52px;
  right: 0;
  width: 220px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
  z-index: 999;
}

.dropdown-header { padding: 14px 16px; border-bottom: 1px solid var(--border); }
.dropdown-name { display: block; font-weight: 600; font-size: 14px; color: var(--text-primary); }
.dropdown-email { display: block; font-size: 12px; color: var(--text-secondary); margin-top: 2px; }

.dropdown-menu { padding: 8px; }

.dropdown-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 10px 12px;
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 14px;
  cursor: pointer;
  border-radius: 8px;
  text-decoration: none;
  font-family: inherit;
}

.dropdown-item:hover { background: var(--bg-hover); color: var(--primary); }

.dropdown-item--danger:hover { background: #fef2f2; color: #ef4444; }

.dropdown-item .material-symbols-outlined { font-size: 20px; }

.cta-btn {
  background: var(--primary) !important;
  border: none !important;
  border-radius: 8px !important;
  color: var(--on-primary) !important;
  font-weight: 600 !important;
  height: 40px !important;
  padding: 0 20px !important;
}

.cta-btn:hover {
  background: var(--primary-dark) !important;
}

/* ── Hero ── */
.hero {
  max-width: 1200px;
  margin: 0 auto;
  padding: 64px 24px 80px;
}

.hero-inner {
  display: flex;
  align-items: center;
  gap: 48px;
}

.hero-content {
  flex: 1;
}

.badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 16px;
  border-radius: 999px;
  background: rgba(74, 124, 89, 0.1);
  border: 1px solid rgba(74, 124, 89, 0.2);
  margin-bottom: 24px;
  font-size: 13px;
  font-weight: 600;
  color: var(--primary);
  letter-spacing: 0.02em;
}

.hero-title {
  font-size: 48px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.15;
  margin-bottom: 16px;
  letter-spacing: -0.02em;
}

.hero-desc {
  font-size: 18px;
  color: var(--text-secondary);
  max-width: 560px;
  line-height: 1.6;
  margin-bottom: 32px;
}

.text-primary {
  color: var(--primary);
}

.hero-actions {
  display: flex;
  gap: 16px;
  margin-bottom: 48px;
}

.hero-btn {
  height: 52px !important;
  padding: 0 32px !important;
  font-size: 16px !important;
  font-weight: 600 !important;
  border-radius: 10px !important;
}

.hero-btn--ghost {
  border: 2px solid var(--primary) !important;
  color: var(--primary) !important;
  background: transparent !important;
}

.hero-btn--ghost:hover {
  background: rgba(74, 124, 89, 0.05) !important;
}

.trust-row {
  display: flex;
  align-items: center;
  gap: 16px;
  font-size: 12px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-weight: 600;
}

.trust-logos {
  display: flex;
  gap: 16px;
  opacity: 0.5;
}

.trust-logo {
  font-weight: 700;
  font-style: italic;
}

.hero-visual {
  flex: 1;
  display: flex;
  justify-content: center;
}

.hero-image-wrapper {
  position: relative;
}

.hero-image-placeholder {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 32px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  max-width: 400px;
}

.hero-img-caption {
  font-size: 13px;
  color: var(--text-muted);
}

/* ── Features ── */
.features {
  background: rgba(255, 255, 255, 0.5);
  padding: 80px 0;
}

.features-inner {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 24px;
}

.section-header {
  text-align: center;
  margin-bottom: 48px;
}

.section-header h2 {
  font-size: 32px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.section-header p {
  font-size: 16px;
  color: var(--text-secondary);
  max-width: 640px;
  margin: 0 auto;
}

.feature-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}

.feature-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 32px 24px;
  box-shadow: var(--shadow-card);
  transition: transform 0.3s ease, background-color 0.2s ease, box-shadow 0.3s ease;
}

.feature-card:hover {
  transform: translateY(-2px);
  background-color: var(--bg-hover);
  box-shadow: var(--shadow-hover);
}

.feature-icon {
  width: 48px;
  height: 48px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 16px;
}

.feature-icon .material-symbols-outlined {
  font-size: 28px;
}

.feature-card h3 {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.feature-card p {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.6;
}

/* ── How It Works ── */
.how-it-works {
  padding: 80px 24px;
  max-width: 1200px;
  margin: 0 auto;
}

.steps-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
  margin-top: 48px;
}

.step-card {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.step-number {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: var(--primary);
  color: var(--on-primary);
  font-size: 24px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 4px solid var(--bg-base);
}

.step-card h4 {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
}

.step-card p {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.5;
  max-width: 200px;
}

/* ── Testimonials ── */
.testimonials {
  background: rgba(232, 239, 241, 0.3);
  padding: 80px 0;
}

.testimonial-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}

.testimonial-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 24px;
  box-shadow: var(--shadow-card);
  border-left: 4px solid var(--primary);
}

.stars {
  display: flex;
  gap: 2px;
  margin-bottom: 12px;
}

.testimonial-text {
  font-size: 15px;
  color: var(--text-primary);
  line-height: 1.6;
  font-style: italic;
  margin-bottom: 16px;
}

.testimonial-author {
  display: flex;
  align-items: center;
  gap: 12px;
}

.author-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--primary-light);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 16px;
}

.author-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.author-role {
  font-size: 12px;
  color: var(--text-secondary);
}

/* ── CTA ── */
.cta-section {
  padding: 80px 24px;
}

.cta-card {
  max-width: 1200px;
  margin: 0 auto;
  background: var(--primary-light);
  border-radius: 24px;
  padding: 64px 48px;
  text-align: center;
  border: 1px solid rgba(74, 124, 89, 0.1);
  box-shadow: var(--shadow-card);
}

.cta-card h2 {
  font-size: 48px;
  font-weight: 700;
  color: var(--primary);
  margin-bottom: 16px;
  letter-spacing: -0.02em;
}

.cta-card p {
  font-size: 18px;
  color: var(--text-secondary);
  max-width: 640px;
  margin: 0 auto 32px;
}

.cta-btn-large {
  height: 56px !important;
  padding: 0 48px !important;
  font-size: 18px !important;
  font-weight: 700 !important;
  border-radius: 12px !important;
}

.cta-note {
  font-size: 12px;
  color: rgba(74, 124, 89, 0.6);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-top: 16px;
}

/* ── Responsive ── */
@media (max-width: 1024px) {
  .hero-inner {
    flex-direction: column;
    text-align: center;
  }
  .hero-desc {
    margin: 0 auto 32px;
  }
  .hero-actions {
    justify-content: center;
  }
  .trust-row {
    justify-content: center;
  }
  .feature-grid,
  .testimonial-grid {
    grid-template-columns: 1fr;
    max-width: 480px;
    margin: 0 auto;
  }
  .steps-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .cta-card h2 {
    font-size: 32px;
  }
}

@media (max-width: 640px) {
  .nav-inner {
    padding: 12px 16px;
  }
  .nav-links {
    display: none;
  }
  .hero {
    padding: 40px 16px 48px;
  }
  .hero-title {
    font-size: 32px;
  }
  .steps-grid {
    grid-template-columns: 1fr;
  }
  .cta-card {
    padding: 40px 24px;
  }
  .cta-card h2 {
    font-size: 28px;
  }
}
</style>
