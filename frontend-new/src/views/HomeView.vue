<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import AppNav from '@/components/layout/AppNav.vue'
import AppFooter from '@/components/layout/AppFooter.vue'

const router = useRouter()
const userStore = useUserStore()

const stats = [
  { value: '50K+', label: '活跃开发者' },
  { value: '120K+', label: '模拟面试' },
  { value: '4.9', label: '平均评分' },
  { value: '95%', label: '推荐率' },
]

const features = [
  {
    icon: 'mic',
    title: '语音模拟面试',
    desc: 'AI 实时提问，支持语音回答与转录，还原真实高压面试场景。',
    gradient: 'linear-gradient(135deg, #6366F1, #8B5CF6)',
  },
  {
    icon: 'analytics',
    title: '多维度评分',
    desc: '技术深度、表达沟通、逻辑思维等多维度量化分析，精准定位水平。',
    gradient: 'linear-gradient(135deg, #10B981, #34D399)',
  },
  {
    icon: 'target',
    title: '薄弱点打击',
    desc: '自动识别知识盲区，生成个性化学习路径，让训练更有针对性。',
    gradient: 'linear-gradient(135deg, #F59E0B, #EF4444)',
  },
  {
    icon: 'forum',
    title: 'AI 追问深挖',
    desc: '根据你的回答智能追问，考察底层原理与项目实战经验。',
    gradient: 'linear-gradient(135deg, #EC4899, #8B5CF6)',
  },
  {
    icon: 'description',
    title: '结构化报告',
    desc: '面试结束即生成雷达图、参考答案与改进建议，可导出分享。',
    gradient: 'linear-gradient(135deg, #3B82F6, #6366F1)',
  },
  {
    icon: 'bolt',
    title: '即时反馈',
    desc: '异步流式响应，AI 评分秒级返回，无需等待即可查看本轮表现。',
    gradient: 'linear-gradient(135deg, #8B5CF6, #EC4899)',
  },
]

const steps = [
  { num: '01', title: '选择岗位', desc: 'Java / Python / 前端，匹配目标岗位题库' },
  { num: '02', title: '配置难度', desc: '初级到高级，自适应你的当前水平' },
  { num: '03', title: '全真模拟', desc: '15-20 分钟多轮问答，AI 实时评分追问' },
  { num: '04', title: '复盘提升', desc: '查看报告，针对薄弱点持续训练' },
]
</script>

<template>
  <div class="home-page">
    <AppNav />

    <!-- Hero -->
    <section class="hero">
      <div class="hero-bg">
        <div class="glow glow-1"></div>
        <div class="glow glow-2"></div>
        <div class="grid-overlay"></div>
      </div>
      <div class="hero-inner container">
        <div class="hero-content fade-in-up">
          <div class="hero-badge">
            <span class="material-symbols-outlined filled" style="font-size: 14px">auto_awesome</span>
            <span>AI 驱动 · 实时评分 · 个性化训练</span>
          </div>
          <h1 class="hero-title">
            让每一次面试<br />
            都成为通往 <span class="gradient-text">offer</span> 的阶梯
          </h1>
          <p class="hero-desc">
            基于大语言模型的实时反馈系统，覆盖 Java、Python、前端等主流技术栈。
            多维度量化评分，精准定位薄弱点，助你拿下理想职位。
          </p>
          <div class="hero-actions">
            <button class="btn btn-primary hero-btn" @click="router.push(userStore.isLoggedIn ? '/dashboard' : '/register')">
              <span class="material-symbols-outlined">rocket_launch</span>
              {{ userStore.isLoggedIn ? '进入控制台' : '立即免费开始' }}
            </button>
            <button class="btn btn-ghost hero-btn" @click="router.push('/pricing')">
              查看价格
            </button>
          </div>
          <div class="hero-trust">
            <span>深受开发者信赖</span>
            <div class="trust-logos">
              <span>Google</span>
              <span>·</span>
              <span>Microsoft</span>
              <span>·</span>
              <span>Stripe</span>
              <span>·</span>
              <span>Meta</span>
            </div>
          </div>
        </div>

        <div class="hero-visual fade-in-up stagger-2">
          <div class="visual-card card-glass">
            <div class="visual-header">
              <div class="visual-dot" style="background: #EF4444"></div>
              <div class="visual-dot" style="background: #F59E0B"></div>
              <div class="visual-dot" style="background: #10B981"></div>
              <span class="visual-title">面试进行中</span>
            </div>
            <div class="visual-body">
              <div class="visual-question">
                <span class="q-label">AI 面试官</span>
                <p>请描述一下 Redis 分布式锁的实现原理，以及如何防止超卖？</p>
              </div>
              <div class="visual-answer">
                <span class="q-label user">你的回答</span>
                <div class="typing-indicator">
                  <span></span><span></span><span></span>
                </div>
              </div>
              <div class="visual-score">
                <div class="score-item">
                  <span class="score-label">技术深度</span>
                  <div class="score-bar">
                    <div class="score-fill" style="width: 88%; background: var(--gradient-primary)"></div>
                  </div>
                  <span class="score-val">88</span>
                </div>
                <div class="score-item">
                  <span class="score-label">表达沟通</span>
                  <div class="score-bar">
                    <div class="score-fill" style="width: 76%; background: var(--gradient-accent)"></div>
                  </div>
                  <span class="score-val">76</span>
                </div>
              </div>
            </div>
          </div>
          <div class="floating-tag tag-1">
            <span class="material-symbols-outlined" style="font-size: 16px; color: var(--accent)">check_circle</span>
            实时评分
          </div>
          <div class="floating-tag tag-2">
            <span class="material-symbols-outlined" style="font-size: 16px; color: var(--primary-light)">bolt</span>
            AI 追问
          </div>
        </div>
      </div>
    </section>

    <!-- Stats -->
    <section class="stats-section">
      <div class="container">
        <div class="stats-grid">
          <div v-for="s in stats" :key="s.label" class="stat-card">
            <div class="stat-value gradient-text">{{ s.value }}</div>
            <div class="stat-label">{{ s.label }}</div>
          </div>
        </div>
      </div>
    </section>

    <!-- Features -->
    <section class="features-section">
      <div class="container">
        <div class="section-header">
          <div class="section-badge">核心能力</div>
          <h2>掌握面试的每一个维度</h2>
          <p>从提问到评分，从反馈到复盘，构建完整的面试训练闭环</p>
        </div>
        <div class="feature-grid">
          <div
            v-for="(f, i) in features"
            :key="f.title"
            class="feature-card glow-border fade-in-up"
            :class="`stagger-${(i % 5) + 1}`"
          >
            <div class="feature-icon" :style="{ background: f.gradient }">
              <span class="material-symbols-outlined filled">{{ f.icon }}</span>
            </div>
            <h3>{{ f.title }}</h3>
            <p>{{ f.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- How It Works -->
    <section class="steps-section">
      <div class="container">
        <div class="section-header">
          <div class="section-badge">使用流程</div>
          <h2>四步开启你的训练</h2>
        </div>
        <div class="steps-grid">
          <div v-for="(s, i) in steps" :key="s.num" class="step-card">
            <div class="step-num">{{ s.num }}</div>
            <h4>{{ s.title }}</h4>
            <p>{{ s.desc }}</p>
            <div v-if="i < steps.length - 1" class="step-arrow">
              <span class="material-symbols-outlined">arrow_forward</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- CTA -->
    <section class="cta-section">
      <div class="container">
        <div class="cta-card card-glass">
          <div class="cta-glow"></div>
          <h2>准备好迎接下一场面试了吗？</h2>
          <p>加入 50,000+ 名开发者的行列，用 InterviewPilot 拿下理想 offer</p>
          <button class="btn btn-primary cta-btn" @click="router.push(userStore.isLoggedIn ? '/dashboard' : '/register')">
            <span class="material-symbols-outlined">rocket_launch</span>
            {{ userStore.isLoggedIn ? '进入控制台' : '立即开启免费训练' }}
          </button>
          <p class="cta-note">
            {{ userStore.isLoggedIn ? '持续练习，持续进步' : '无需绑定信用卡 · 包含 3 次免费模拟' }}
          </p>
        </div>
      </div>
    </section>

    <AppFooter />
  </div>
</template>

<style scoped>
.home-page {
  min-height: 100vh;
  background: var(--bg-base);
}

/* ── Hero ── */
.hero {
  position: relative;
  min-height: 88vh;
  display: flex;
  align-items: center;
  overflow: hidden;
  padding: 80px 0 60px;
}
.hero-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
}
.glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(100px);
  animation: float 12s ease-in-out infinite;
}
.glow-1 {
  top: -20%;
  left: -10%;
  width: 60%;
  height: 70%;
  background: radial-gradient(ellipse, var(--primary-glow), transparent 60%);
}
.glow-2 {
  bottom: -20%;
  right: -10%;
  width: 50%;
  height: 60%;
  background: radial-gradient(ellipse, var(--accent-glow), transparent 60%);
  animation-direction: reverse;
}
.grid-overlay {
  position: absolute;
  inset: 0;
  background-image: linear-gradient(rgba(255, 255, 255, 0.02) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.02) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: radial-gradient(ellipse at center, #000 30%, transparent 70%);
}

.hero-inner {
  display: grid;
  grid-template-columns: 1.1fr 1fr;
  gap: 64px;
  align-items: center;
  position: relative;
  z-index: 1;
}

.hero-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px;
  border-radius: var(--radius-full);
  background: var(--primary-soft);
  border: 1px solid var(--border-primary);
  font-size: 13px;
  font-weight: 600;
  color: var(--primary-light);
  margin-bottom: 24px;
}

.hero-title {
  font-size: 56px;
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: -0.03em;
  color: var(--text-primary);
  margin-bottom: 20px;
}

.hero-desc {
  font-size: 18px;
  color: var(--text-secondary);
  line-height: 1.7;
  max-width: 540px;
  margin-bottom: 32px;
}

.hero-actions {
  display: flex;
  gap: 14px;
  margin-bottom: 40px;
}
.hero-btn {
  height: 52px;
  padding: 0 28px;
  font-size: 15px;
}

.hero-trust {
  display: flex;
  align-items: center;
  gap: 14px;
  font-size: 12px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-weight: 600;
}
.trust-logos {
  display: flex;
  gap: 8px;
  opacity: 0.7;
}

/* ── Hero Visual ── */
.hero-visual {
  position: relative;
}
.visual-card {
  border-radius: var(--radius-xl);
  padding: 0;
  overflow: hidden;
  box-shadow: var(--shadow-lg);
  border: 1px solid var(--border-strong);
}
.visual-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 18px;
  background: var(--bg-deep);
  border-bottom: 1px solid var(--border);
}
.visual-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
}
.visual-title {
  margin-left: 8px;
  font-size: 13px;
  color: var(--text-muted);
  font-weight: 500;
}
.visual-body {
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.visual-question,
.visual-answer {
  padding: 14px 16px;
  border-radius: var(--radius-md);
}
.visual-question {
  background: var(--primary-soft);
  border: 1px solid var(--border-primary);
}
.visual-answer {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
}
.q-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--primary-light);
  display: block;
  margin-bottom: 6px;
}
.q-label.user {
  color: var(--text-muted);
}
.visual-question p {
  font-size: 14px;
  color: var(--text-primary);
  line-height: 1.6;
}
.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 4px 0;
}
.typing-indicator span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--primary-light);
  animation: pulse 1.4s infinite;
}
.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}
.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}
.visual-score {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 4px;
}
.score-item {
  display: grid;
  grid-template-columns: 80px 1fr 32px;
  gap: 12px;
  align-items: center;
}
.score-label {
  font-size: 12px;
  color: var(--text-secondary);
}
.score-bar {
  height: 6px;
  background: var(--bg-deep);
  border-radius: var(--radius-full);
  overflow: hidden;
}
.score-fill {
  height: 100%;
  border-radius: var(--radius-full);
  animation: fadeInUp 1s ease-out;
}
.score-val {
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 700;
  color: var(--text-primary);
  text-align: right;
}

.floating-tag {
  position: absolute;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border-radius: var(--radius-full);
  background: var(--bg-surface);
  border: 1px solid var(--border-strong);
  box-shadow: var(--shadow-card);
  font-size: 12px;
  font-weight: 600;
  color: var(--text-primary);
  backdrop-filter: blur(12px);
  animation: float 6s ease-in-out infinite;
}
.tag-1 {
  top: -16px;
  right: -20px;
}
.tag-2 {
  bottom: 40px;
  left: -24px;
  animation-delay: 1s;
}

/* ── Stats ── */
.stats-section {
  padding: 48px 0;
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  background: var(--bg-deep);
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
}
.stat-card {
  text-align: center;
  padding: 20px;
  border-radius: var(--radius-md);
  background: var(--bg-surface);
  border: 1px solid var(--border);
  transition: var(--transition);
}
.stat-card:hover {
  border-color: var(--border-primary);
  transform: translateY(-2px);
}
.stat-value {
  font-size: 40px;
  font-weight: 800;
  line-height: 1;
  margin-bottom: 8px;
}
.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  font-weight: 500;
}

/* ── Section Header ── */
.section-header {
  text-align: center;
  margin-bottom: 56px;
}
.section-badge {
  display: inline-block;
  padding: 4px 14px;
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
.section-header h2 {
  font-size: 40px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  margin-bottom: 12px;
}
.section-header p {
  font-size: 16px;
  color: var(--text-secondary);
  max-width: 560px;
  margin: 0 auto;
}

/* ── Features ── */
.features-section {
  padding: 96px 0;
}
.feature-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}
.feature-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xl);
  padding: 32px;
  transition: var(--transition);
  position: relative;
  overflow: hidden;
}
.feature-card:hover {
  transform: translateY(-6px);
  border-color: var(--border-primary);
  box-shadow: var(--shadow-lg), 0 0 60px var(--primary-glow);
}
.feature-icon {
  width: 56px;
  height: 56px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 20px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3);
}
.feature-icon .material-symbols-outlined {
  font-size: 28px;
  color: #fff;
}
.feature-card h3 {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 10px;
}
.feature-card p {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.7;
}

/* ── Steps ── */
.steps-section {
  padding: 96px 0;
  background: var(--bg-deep);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}
.steps-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
}
.step-card {
  position: relative;
  padding: 32px 24px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  transition: var(--transition);
}
.step-card:hover {
  border-color: var(--border-primary);
  transform: translateY(-4px);
}
.step-num {
  font-size: 32px;
  font-weight: 800;
  font-family: var(--font-mono);
  background: var(--gradient-text);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin-bottom: 16px;
}
.step-card h4 {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.step-card p {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.6;
}
.step-arrow {
  position: absolute;
  right: -20px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-muted);
  z-index: 2;
}
.step-arrow .material-symbols-outlined {
  font-size: 24px;
}

/* ── CTA ── */
.cta-section {
  padding: 96px 0;
}
.cta-card {
  position: relative;
  text-align: center;
  padding: 72px 48px;
  border-radius: var(--radius-xl);
  overflow: hidden;
  border: 1px solid var(--border-strong);
}
.cta-glow {
  position: absolute;
  top: -50%;
  left: 50%;
  transform: translateX(-50%);
  width: 80%;
  height: 100%;
  background: radial-gradient(ellipse, var(--primary-glow), transparent 60%);
  filter: blur(60px);
  pointer-events: none;
}
.cta-card h2 {
  position: relative;
  font-size: 44px;
  font-weight: 800;
  color: var(--text-primary);
  margin-bottom: 16px;
  letter-spacing: -0.02em;
}
.cta-card > p {
  position: relative;
  font-size: 17px;
  color: var(--text-secondary);
  max-width: 560px;
  margin: 0 auto 32px;
}
.cta-btn {
  position: relative;
  height: 56px;
  padding: 0 36px;
  font-size: 16px;
}
.cta-note {
  position: relative;
  font-size: 12px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-weight: 600;
  margin-top: 20px;
}

/* ── 响应式 ── */
@media (max-width: 1024px) {
  .hero-inner {
    grid-template-columns: 1fr;
    gap: 48px;
  }
  .hero-title {
    font-size: 44px;
  }
  .feature-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .steps-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .step-arrow {
    display: none;
  }
}
@media (max-width: 640px) {
  .hero {
    padding: 40px 0;
  }
  .hero-title {
    font-size: 32px;
  }
  .hero-actions {
    flex-direction: column;
  }
  .hero-btn {
    width: 100%;
  }
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .feature-grid,
  .steps-grid {
    grid-template-columns: 1fr;
  }
  .section-header h2 {
    font-size: 28px;
  }
  .cta-card {
    padding: 48px 24px;
  }
  .cta-card h2 {
    font-size: 28px;
  }
  .floating-tag {
    display: none;
  }
}
</style>
