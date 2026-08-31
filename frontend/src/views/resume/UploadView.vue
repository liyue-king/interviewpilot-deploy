<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { uploadResume, startResumeInterview, getResumeList } from '@/api'

const router = useRouter()

const DIFFICULTIES = [
  { key: '初级', desc: '基础概念与原理' },
  { key: '中级', desc: '项目实战与原理结合' },
  { key: '高级', desc: '架构设计与深度难点' },
]

const file = ref(null)
const difficulty = ref('中级')
const analyzing = ref(false)
const starting = ref(false)
const isDragging = ref(false)
const fileInputRef = ref(null)

// 分析结果
const result = ref(null) // { resume_id, position, question_count, questions, reused }

// 历史简历
const historyList = ref([])
const pickStarting = ref(null)

function pickFile() {
  fileInputRef.value?.click()
}

function onFileChange(e) {
  const f = e.target.files?.[0]
  if (f) setFile(f)
  e.target.value = ''
}

function onDrop(e) {
  isDragging.value = false
  const f = e.dataTransfer?.files?.[0]
  if (f) setFile(f)
}

function setFile(f) {
  const ext = (f.name.split('.').pop() || '').toLowerCase()
  if (!['pdf', 'docx', 'txt', 'md'].includes(ext)) {
    ElMessage.warning('仅支持 PDF / DOCX / TXT 格式简历')
    return
  }
  if (f.size > 10 * 1024 * 1024) {
    ElMessage.warning('文件过大，请上传 10MB 以内的简历')
    return
  }
  file.value = f
  result.value = null
}

async function analyze() {
  if (!file.value) {
    ElMessage.warning('请先选择简历文件')
    return
  }
  analyzing.value = true
  try {
    const res = await uploadResume(file.value, difficulty.value)
    result.value = res.data
    ElMessage.success(
      res.data.reused
        ? '命中题库，直接复用已提取的题目'
        : `分析完成，提取到 ${res.data.question_count} 道针对性题目`
    )
  } catch (e) {
    // 拦截器已提示
  } finally {
    analyzing.value = false
  }
}

async function startInterview(resumeId) {
  pickStarting.value = resumeId
  starting.value = true
  try {
    const res = await startResumeInterview(resumeId)
    const sid = res.data?.session_id
    if (sid) {
      router.push(`/resume/interview/${sid}`)
    }
  } catch (e) {
    // 拦截器已提示
  } finally {
    starting.value = false
    pickStarting.value = null
  }
}

async function loadHistory() {
  try {
    const res = await getResumeList()
    historyList.value = res.data || []
  } catch (e) {
    historyList.value = []
  }
}

onMounted(loadHistory)
</script>

<template>
  <div class="upload-page">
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
        <h1>简历面试</h1>
        <p>上传简历，AI 将分析你的技能与项目经历，生成针对性面试题。同样的简历将直接复用题库，无需重复分析。</p>
      </div>

      <div class="content-grid">
        <!-- 历史简历 → 主路径（有记录时置顶展示） -->
        <section v-if="historyList.length" class="card resume-pick-card">
          <div class="card-title">
            <span class="material-symbols-outlined">badge</span>
            选择已有简历直接开始
          </div>
          <ul class="pick-list">
            <li v-for="r in historyList" :key="r.id" class="pick-item">
              <div class="pick-info">
                <div class="pick-filename">{{ r.filename }}</div>
                <div class="pick-meta">
                  {{ r.position || '通用岗位' }} · {{ r.difficulty }} · {{ r.question_count }} 题
                </div>
              </div>
              <button class="btn btn-primary no-arrow" :disabled="starting" @click="startInterview(r.id)">
                <span v-if="starting && pickStarting === r.id" class="spinner" style="width:16px;height:16px;border-width:2px"></span>
                <span v-else class="material-symbols-outlined">play_arrow</span>
                {{ pickStarting === r.id ? '面试创建中...' : '直接面试' }}
              </button>
            </li>
          </ul>
        </section>

        <!-- 上传与分析（主路径无历史时展示；有历史时作为"或上传新简历"） -->
        <section class="card upload-card">
          <div class="card-title">
            <span class="material-symbols-outlined">{{ historyList.length ? 'add' : 'upload_file' }}</span>
            {{ historyList.length ? '或上传新简历' : '上传简历' }}
          </div>

          <div
            class="drop-zone"
            :class="{ dragging: isDragging, 'has-file': file }"
            @click="pickFile"
            @dragover.prevent="isDragging = true"
            @dragleave="isDragging = false"
            @drop.prevent="onDrop"
          >
            <input
              ref="fileInputRef"
              type="file"
              accept=".pdf,.docx,.txt,.md"
              style="display: none"
              @change="onFileChange"
            />
            <template v-if="!file">
              <span class="material-symbols-outlined dz-icon">cloud_upload</span>
              <div class="dz-text">点击选择或拖拽简历到此处</div>
              <div class="dz-hint">支持 PDF / DOCX / TXT，不超过 10MB</div>
            </template>
            <template v-else>
              <span class="material-symbols-outlined dz-icon filled">description</span>
              <div class="dz-text">{{ file.name }}</div>
              <div class="dz-hint">{{ (file.size / 1024).toFixed(0) }} KB · 点击重新选择</div>
            </template>
          </div>

          <div class="diff-section">
            <div class="diff-label">选择面试难度</div>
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
            class="btn btn-primary analyze-btn"
            :disabled="!file || analyzing"
            @click="analyze"
          >
            <span class="material-symbols-outlined">{{ analyzing ? 'hourglass_top' : 'psychology' }}</span>
            {{ analyzing ? 'AI 分析中，请稍候...' : '分析简历并出题' }}
          </button>
        </section>

        <!-- 分析结果 -->
        <section v-if="result" class="card result-card">
          <div class="card-title">
            <span class="material-symbols-outlined">fact_check</span>
            分析结果
            <span v-if="result.reused" class="reuse-badge">题库复用</span>
          </div>

          <div class="position-line">
            <span class="material-symbols-outlined">work</span>
            推断目标岗位：<strong>{{ result.position }}</strong>
            <span class="q-count">共 {{ result.question_count }} 题</span>
          </div>

          <ul class="question-list">
            <li v-for="(q, i) in result.questions" :key="q.id || i" class="question-item">
              <div class="q-num">{{ i + 1 }}</div>
              <div class="q-body">
                <div class="q-text">{{ q.question }}</div>
                <div class="q-cat">{{ q.category }}</div>
              </div>
            </li>
          </ul>

          <button
            class="btn btn-primary start-btn"
            :disabled="starting"
            @click="startInterview(result.resume_id)"
          >
            <span class="material-symbols-outlined">play_circle</span>
            {{ starting ? '正在创建面试...' : '开始面试' }}
          </button>
        </section>
      </div>
    </main>
  </div>
</template>

<style scoped>
.upload-page {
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
  max-width: 960px;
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

.content-grid {
  display: flex;
  flex-direction: column;
  gap: 20px;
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
  margin-bottom: 18px;
}
.card-title .material-symbols-outlined {
  color: var(--primary-light);
}

.drop-zone {
  border: 2px dashed var(--border-strong);
  border-radius: var(--radius-md);
  padding: 36px 20px;
  text-align: center;
  cursor: pointer;
  transition: var(--transition);
}
.drop-zone:hover,
.drop-zone.dragging {
  border-color: var(--primary);
  background: var(--primary-soft);
}
.drop-zone.has-file {
  border-style: solid;
  border-color: var(--accent);
}
.dz-icon {
  font-size: 42px;
  color: var(--primary-light);
  margin-bottom: 10px;
}
.dz-text {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 6px;
  word-break: break-all;
}
.dz-hint {
  font-size: 12px;
  color: var(--text-muted);
}

.diff-section {
  margin-top: 22px;
}
.diff-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 10px;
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

.analyze-btn,
.start-btn {
  width: 100%;
  height: 46px;
  margin-top: 22px;
  font-size: 15px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.analyze-btn:disabled,
.start-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.reuse-badge {
  margin-left: auto;
  font-size: 11px;
  font-weight: 600;
  color: var(--accent);
  background: rgba(16, 185, 129, 0.12);
  border: 1px solid rgba(16, 185, 129, 0.3);
  padding: 2px 10px;
  border-radius: 999px;
}
.position-line {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 16px;
}
.position-line strong {
  color: var(--primary-light);
}
.q-count {
  margin-left: auto;
  font-size: 12px;
  color: var(--text-muted);
}

.question-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 360px;
  overflow-y: auto;
}
.question-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  background: var(--bg-deep);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
}
.q-num {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--primary);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.q-text {
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-primary);
}
.q-cat {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 4px;
}

.resume-pick-card {
  border-color: var(--primary);
  background: var(--primary-soft);
}
.pick-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.pick-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  transition: var(--transition);
}
.pick-item:hover {
  border-color: var(--primary);
}
.pick-filename {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  word-break: break-all;
}
.pick-meta {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 2px;
}
.no-arrow {
  white-space: nowrap;
  gap: 6px;
}
.btn.no-arrow {
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
</style>
