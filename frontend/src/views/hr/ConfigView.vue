<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { startHrInterview } from '@/api'

const router = useRouter()

const DIFFICULTIES = [
  { key: '初级', desc: '基础自我认知' },
  { key: '中级', desc: '案例支撑' },
  { key: '高级', desc: '深度反思与冲突处理' },
]

const companyName = ref('')
const position = ref('')
const difficulty = ref('中级')
const starting = ref(false)

async function handleStart() {
  if (!companyName.value.trim()) {
    ElMessage.warning('请输入公司名称')
    return
  }
  starting.value = true
  try {
    const res = await startHrInterview({
      company_name: companyName.value.trim(),
      position: position.value.trim(),
      difficulty: difficulty.value,
    })
    const data = res.data || {}
    const sid = data.session_id
    if (!sid) {
      ElMessage.error('未获取到会话 ID，请重试')
      return
    }
    ElMessage.success('公司介绍已生成，进入阅读环节')
    router.push({
      name: 'HrReading',
      params: { id: sid },
      // 携带介绍数据，避免阅读页再次请求
      state: { intro: data },
    })
  } catch (e) {
    // 拦截器已提示
  } finally {
    starting.value = false
  }
}
</script>

<template>
  <div class="hr-config-page">
    <header class="top-bar">
      <div class="brand" @click="router.push('/dashboard')">
        <span class="material-symbols-outlined filled">bolt</span>
        <span class="brand-name">InterviewPilot</span>
      </div>
      <button class="btn-back" @click="router.push('/dashboard')">
        <span class="material-symbols-outlined">arrow_back</span>
        返回控制台
      </button>
    </header>

    <main class="page-main">
      <div class="page-title">
        <h1>人事面试</h1>
        <p>AI 将生成一段公司介绍供你 5 分钟阅读，随后开展 HR 五维度问答模拟（求职动机 / 团队协作 / 文化契合 / 压力应对 / 职业规划）。</p>
      </div>

      <section class="card form-card">
        <div class="card-title">
          <span class="material-symbols-outlined">business_center</span>
          面试配置
        </div>

        <div class="form-group">
          <label class="form-label">公司名称</label>
          <input
            v-model="companyName"
            class="form-input"
            placeholder="如：数智未来科技有限公司"
            maxlength="100"
          />
        </div>

        <div class="form-group">
          <label class="form-label">目标岗位</label>
          <input
            v-model="position"
            class="form-input"
            placeholder="如：后端工程师（留空则用通用岗位）"
            maxlength="50"
          />
        </div>

        <div class="form-group">
          <label class="form-label">面试难度</label>
          <div class="diff-group">
            <button
              v-for="d in DIFFICULTIES"
              :key="d.key"
              class="diff-pill"
              :class="{ active: difficulty === d.key }"
              @click="difficulty = d.key"
            >
              <span class="diff-key">{{ d.key }}</span>
              <span class="diff-desc">{{ d.desc }}</span>
            </button>
          </div>
        </div>

        <button
          class="btn btn-primary submit-btn"
          :disabled="starting"
          @click="handleStart"
        >
          <span class="material-symbols-outlined">{{ starting ? 'hourglass_top' : 'auto_awesome' }}</span>
          {{ starting ? 'AI 生成公司介绍中...' : '生成公司介绍并开始' }}
        </button>
        <p class="submit-tip">
          <span class="material-symbols-outlined">info</span>
          生成介绍约需 10-20 秒，请耐心等待
        </p>
      </section>
    </main>
  </div>
</template>

<style scoped>
.hr-config-page {
  min-height: 100vh;
  background: var(--bg-base);
}
.top-bar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 56px;
  z-index: 50;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: rgba(11, 15, 23, 0.7);
  backdrop-filter: blur(20px) saturate(180%);
  border-bottom: 1px solid var(--border);
}
.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: var(--primary-light);
}
.brand-name {
  font-weight: 700;
  color: var(--text-primary);
}
.btn-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: transparent;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 13px;
  cursor: pointer;
  transition: var(--transition);
}
.btn-back:hover {
  color: var(--text-primary);
  border-color: var(--border-strong);
}

.page-main {
  max-width: 720px;
  margin: 0 auto;
  padding: 96px 24px 48px;
}
.page-title h1 {
  font-size: 28px;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.page-title p {
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.7;
  margin-bottom: 28px;
}

.card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 24px;
}
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 22px;
}
.card-title .material-symbols-outlined {
  color: var(--primary-light);
}

.form-group {
  margin-bottom: 20px;
}
.form-label {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 8px;
}
.form-input {
  width: 100%;
  height: 44px;
  padding: 0 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--bg-deep);
  color: var(--text-primary);
  font-family: inherit;
  font-size: 14px;
  transition: var(--transition);
  box-sizing: border-box;
}
.form-input:focus {
  outline: none;
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-glow);
}
.form-input::placeholder {
  color: var(--text-muted);
}

.diff-group {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}
.diff-pill {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 12px 8px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--bg-deep);
  cursor: pointer;
  font-family: inherit;
  transition: var(--transition);
}
.diff-pill.active {
  border-color: var(--primary);
  background: var(--primary-soft);
}
.diff-key {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
}
.diff-desc {
  font-size: 11px;
  color: var(--text-muted);
}

.submit-btn {
  width: 100%;
  height: 46px;
  margin-top: 8px;
  font-size: 15px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.submit-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.submit-tip {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-top: 12px;
  font-size: 12px;
  color: var(--text-muted);
}
.submit-tip .material-symbols-outlined {
  font-size: 16px;
}

@media (max-width: 640px) {
  .diff-group {
    grid-template-columns: 1fr;
  }
}
</style>
