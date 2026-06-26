<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getInterviewerProfiles, startInterview } from '@/api'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { Timer, UserFilled, Coffee, DataLine, Monitor } from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()

const selectedRole = ref(null)
const selectedDifficulty = ref('中级')
const selectedInterviewer = ref(null)
const profiles = ref([])
const loading = ref(false)

const roles = [
  { id: 'Java', icon: 'Coffee', label: 'Java', desc: 'Spring, JVM, 微服务' },
  { id: 'Python', icon: 'DataLine', label: 'Python', desc: '数据科学, Django, Fast API' },
  { id: '前端开发', icon: 'Monitor', label: '前端开发', desc: 'React, Next.js, 工程化' },
]

const difficulties = ['初级', '中级', '高级']

const roleIcons = { Coffee, DataLine, Monitor }

onMounted(() => {
  getInterviewerProfiles().then((res) => {
    profiles.value = res.data || []
    if (profiles.value.length > 0) {
      selectedInterviewer.value = profiles.value[0].id
    }
  }).catch(() => {})
})

function start() {
  if (!selectedRole.value) {
    ElMessage.warning('请选择面试领域')
    return
  }
  if (!selectedInterviewer.value) {
    ElMessage.warning('请选择面试官')
    return
  }

  loading.value = true
  startInterview({
    position: selectedRole.value,
    difficulty: selectedDifficulty.value,
    interviewer_type: selectedInterviewer.value,
    voice_enabled: true,
  })
    .then((res) => {
      const data = res.data
      router.push(`/interview/${data.interview_id}`)
    })
    .catch((err) => {
      ElMessage.error('开启面试失败，请重试')
      console.error(err)
    })
    .finally(() => {
      loading.value = false
    })
}
</script>

<template>
  <div class="config-page">
    <TopNav />
    <main class="main-content">
      <!-- Welcome -->
      <header class="welcome-section">
        <div class="welcome-accent-line" />
        <h1 class="welcome-title">
          <span class="greeting">下午好，</span>
          <span class="username">{{ userStore.username }}</span>
          <span class="wave">👋</span>
        </h1>
        <p class="welcome-sub">
          <span class="material-symbols-outlined" style="color: var(--primary); font-size: 18px;">trending_up</span>
          <span>今天适合进行一次面试练习</span>
        </p>
      </header>

      <!-- Stats Row -->
      <section class="stats-grid">
        <div v-for="(stat, i) in stats" :key="i" class="stat-card">
          <div class="stat-header">
            <span class="stat-label">{{ stat.label }}</span>
          </div>
          <div class="stat-value-wrap">
            <span class="stat-number">{{ stat.value }}</span>
            <span v-if="stat.unit" class="stat-unit">{{ stat.unit }}</span>
          </div>
          <div class="stat-change">
            <span class="material-symbols-outlined" :style="{ color: stat.trendColor, fontSize: '14px' }">{{ stat.trendIcon }}</span>
            {{ stat.change }}
          </div>
        </div>
      </section>

      <!-- Config Grid -->
      <section class="config-grid">
        <!-- Left: Role & Difficulty -->
        <div class="config-left">
          <!-- Role Selection -->
          <div class="config-card">
            <h3 class="card-title">快速面试配置</h3>
            <div class="card-subtitle">选择面试岗位</div>
            <div class="role-grid">
              <button
                v-for="role in roles"
                :key="role.id"
                class="role-card"
                :class="{ active: selectedRole === role.id }"
                @click="selectedRole = role.id"
              >
                <el-icon :size="20" :color="selectedRole === role.id ? 'var(--on-primary)' : 'var(--primary)'">
                  <component :is="roleIcons[role.icon]" />
                </el-icon>
                <span class="role-label">{{ role.label }}</span>
                <span class="role-desc">{{ role.desc }}</span>
              </button>
            </div>
          </div>

          <!-- Difficulty Selection -->
          <div class="config-card">
            <div class="card-subtitle">选择难度</div>
            <div class="difficulty-pill-group">
              <button
                v-for="d in difficulties"
                :key="d"
                class="diff-pill"
                :class="{ active: selectedDifficulty === d }"
                @click="selectedDifficulty = d"
              >
                {{ d }}
              </button>
            </div>
          </div>
        </div>

        <!-- Right: Interviewer -->
        <div class="config-right">
          <div class="config-card interviewer-card-wrapper">
            <h3 class="card-title">选择面试官</h3>

            <div class="interviewer-list">
              <div
                v-for="profile in profiles"
                :key="profile.id"
                class="interviewer-item"
                :class="{ active: selectedInterviewer === profile.id }"
                @click="selectedInterviewer = profile.id"
              >
                <div v-if="selectedInterviewer === profile.id" class="active-bar"></div>
                <div class="interviewer-avatar">
                  <img v-if="profile.avatar_url" :src="profile.avatar_url" :alt="profile.name" />
                  <span v-else>{{ profile.name?.charAt(0) || 'AI' }}</span>
                </div>
                <div class="interviewer-info">
                  <div class="interviewer-name">{{ profile.name }}</div>
                  <div class="interviewer-tags">
                    <span v-for="tag in (profile.style_tags || [profile.style_tag])" :key="tag" class="interviewer-tag">
                      {{ tag }}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <div class="start-section">
              <button class="start-btn" :disabled="loading" @click="start">
                {{ loading ? '准备中...' : '开始面试' }}
              </button>
              <p class="time-note">
                <el-icon :size="12"><Timer /></el-icon>
                面试预计耗时 15-20 分钟
              </p>
            </div>
          </div>
        </div>
      </section>
    </main>
    <SiteFooter />
  </div>
</template>

<script>
export default {
  data() {
    return {
      stats: [
        { label: '累计面试', value: this.$store?.user?.interviewCount || '--', unit: '', change: '+12%', trendIcon: 'trending_up', trendColor: 'var(--primary)' },
        { label: '平均得分', value: this.$store?.user?.avgScore || '--', unit: '%', change: '+4.2%', trendIcon: 'trending_up', trendColor: 'var(--primary)' },
        { label: '最高分', value: this.$store?.user?.highestScore || '--', unit: '', change: '0%', trendIcon: 'horizontal_rule', trendColor: 'var(--text-muted)' },
        { label: '学习时长', value: '17', unit: 'h', change: '+2.5h', trendIcon: 'trending_up', trendColor: 'var(--primary)' },
      ],
    }
  },
}
</script>

<style scoped>
.config-page {
  background: var(--bg-base);
  min-height: 100vh;
  padding-top: 72px;
  padding-bottom: 48px;
}

.main-content {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 24px;
}

/* ── Welcome ── */
.welcome-section {
  position: relative;
  margin-bottom: 32px;
  padding-left: 20px;
  border-left: 3px solid var(--primary);
}

.welcome-title {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.greeting {
  color: var(--text-secondary);
  font-weight: 400;
}

.username {
  color: var(--primary);
  font-weight: 700;
}

.wave {
  font-size: 28px;
}

.welcome-sub {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--text-secondary);
  font-size: 15px;
  margin-top: 8px;
}

/* ── Stats ── */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 32px;
}

.stat-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px;
  box-shadow: var(--shadow-card);
  transition: transform 0.2s ease, background-color 0.2s ease;
  height: 128px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.stat-card:hover {
  background-color: var(--bg-hover);
}

.stat-header {
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-weight: 600;
  opacity: 0.7;
}

.stat-value-wrap {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.stat-number {
  font-size: 36px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1;
}

.stat-unit {
  font-size: 16px;
  color: var(--text-secondary);
  font-weight: 500;
}

.stat-change {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  font-weight: 500;
  color: var(--primary);
}

/* ── Config Cards ── */
.config-grid {
  display: grid;
  grid-template-columns: 1.8fr 1fr;
  gap: 24px;
  margin-bottom: 32px;
}

.config-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 24px;
  box-shadow: var(--shadow-card);
}

.card-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 16px;
}

.card-subtitle {
  font-size: 12px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-weight: 600;
  margin-bottom: 12px;
}

/* ── Role Cards ── */
.role-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.role-card {
  background: var(--bg-base);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 20px 16px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s ease;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.role-card:hover {
  border-color: var(--primary);
  background: var(--bg-hover);
}

.role-card.active {
  background: var(--primary);
  border-color: var(--primary);
  color: var(--on-primary);
}

.role-card.active .role-desc {
  color: rgba(255, 255, 255, 0.8);
}

.role-label {
  font-weight: 600;
  font-size: 15px;
  color: var(--text-primary);
}

.role-desc {
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.3;
}

/* ── Difficulty Pills ── */
.difficulty-pill-group {
  display: inline-flex;
  background: var(--bg-base);
  padding: 4px;
  border-radius: 10px;
  border: 1px solid var(--border);
}

.diff-pill {
  padding: 8px 20px;
  border-radius: 8px;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  font-family: inherit;
}

.diff-pill:hover {
  background: var(--bg-card);
}

.diff-pill.active {
  background: var(--primary);
  color: var(--on-primary);
  font-weight: 700;
  box-shadow: var(--shadow-sm);
}

/* ── Interviewer List ── */
.interviewer-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 24px;
  flex-grow: 1;
}

.interviewer-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-card);
  cursor: pointer;
  transition: all 0.2s ease;
}

.interviewer-item:hover {
  background: var(--bg-hover);
}

.interviewer-item.active {
  background: var(--primary-light);
  border-color: var(--primary);
  border-width: 2px;
  padding: 13px 15px;
}

.active-bar {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
  background: var(--primary);
  border-radius: 0 2px 2px 0;
}

.interviewer-avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  border: 1px solid var(--border);
  overflow: hidden;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-base);
  color: var(--primary);
  font-weight: 700;
  font-size: 18px;
}

.interviewer-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.interviewer-name {
  font-weight: 600;
  color: var(--text-primary);
  font-size: 14px;
  margin-bottom: 4px;
}

.interviewer-tags {
  display: flex;
  gap: 4px;
}

.interviewer-tag {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 4px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}

.interviewer-tag:nth-child(1) {
  background: rgba(212, 165, 116, 0.15);
  color: var(--accent);
}

.interviewer-tag:nth-child(2) {
  background: rgba(74, 124, 89, 0.1);
  color: var(--primary);
}

/* ── Start Button ── */
.start-section {
  margin-top: 8px;
}

.start-btn {
  width: 100%;
  height: 48px;
  border-radius: 10px;
  border: none;
  background: var(--primary);
  color: var(--on-primary);
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s ease;
}

.start-btn:hover:not(:disabled) {
  background: var(--primary-dark);
}

.start-btn:active:not(:disabled) {
  transform: translateY(1px);
}

.start-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.time-note {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  text-align: center;
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 12px;
}

/* ── Responsive ── */
@media (max-width: 1024px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .config-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
  .role-grid {
    grid-template-columns: 1fr;
  }
  .welcome-title {
    font-size: 24px;
  }
}
</style>
