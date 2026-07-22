<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import {
  getInterviewStatus,
  submitAnswer,
  transcribeAudio,
  synthesizeSpeech,
  endInterview,
} from '@/api'

const STATES = { SPEAKING: 'speaking', LISTENING: 'listening', THINKING: 'thinking' }
const MAX_SECONDS = 25 * 60

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const interviewId = computed(() => route.params.id)

// ── 面试基础信息 ──
const position = ref('面试中')
const difficulty = ref('中级')
const totalQuestions = ref(0)
const answeredCount = ref(0)
const outlineItems = ref([])
const currentQuestionText = ref('')
const aiState = ref(STATES.THINKING)
const elapsed = ref(0)

const progress = computed(() =>
  totalQuestions.value ? Math.round((answeredCount.value / totalQuestions.value) * 100) : 0
)
const formattedTime = computed(() => {
  const m = String(Math.floor(elapsed.value / 60)).padStart(2, '0')
  const s = String(elapsed.value % 60).padStart(2, '0')
  return `${m}:${s}`
})

const stateLabel = computed(() => {
  return {
    [STATES.SPEAKING]: 'AI 提问中',
    [STATES.LISTENING]: '正在聆听',
    [STATES.THINKING]: '思考中',
  }[aiState.value]
})

// ── 计时器 ──
let timerId = null
function startTimer() {
  stopTimer()
  timerId = setInterval(() => {
    elapsed.value++
    if (elapsed.value >= MAX_SECONDS) {
      stopTimer()
      ElMessage.warning('已达到面试时长上限，自动结束')
      handleEndInterview()
    }
  }, 1000)
}
function stopTimer() {
  if (timerId) clearInterval(timerId)
  timerId = null
}

// ── 打字机效果 ──
let typeTimer = null
function startTypewriter(text, cb) {
  if (typeTimer) clearTimeout(typeTimer)
  currentQuestionText.value = ''
  if (!text) {
    cb && cb()
    return
  }
  let i = 0
  const tick = () => {
    if (i >= text.length) {
      typeTimer = null
      cb && cb()
      return
    }
    currentQuestionText.value += text[i++]
    typeTimer = setTimeout(tick, 35)
  }
  tick()
}

// ── TTS 播放 ──
let audioEl = null
async function playTTS(text) {
  if (!text) return
  try {
    const res = await synthesizeSpeech(text)
    const audioBase64 = res.data?.audio
    if (audioBase64) {
      // 后端返回 base64 编码的 WAV 音频
      const byteChars = atob(audioBase64)
      const byteNumbers = new Array(byteChars.length)
      for (let i = 0; i < byteChars.length; i++) {
        byteNumbers[i] = byteChars.charCodeAt(i)
      }
      const byteArray = new Uint8Array(byteNumbers)
      const blob = new Blob([byteArray], { type: res.data?.format ? `audio/${res.data.format}` : 'audio/wav' })
      const url = URL.createObjectURL(blob)
      audioEl = new Audio(url)
      await audioEl.play()
    }
  } catch (e) {
    console.warn('TTS 播放失败', e)
  }
}

// ── 录音 ──
const inputMode = ref('voice')
const isRecording = ref(false)
const transcript = ref('')
const recordSeconds = ref(0)
const textAnswer = ref('')
let recorder = null
let recChunks = []
let recTimer = null
let audioStream = null

const formattedRecord = computed(() => {
  const m = String(Math.floor(recordSeconds.value / 60)).padStart(2, '0')
  const s = String(recordSeconds.value % 60).padStart(2, '0')
  return `${m}:${s}`
})

async function startRecording() {
  try {
    audioStream = await navigator.mediaDevices.getUserMedia({ audio: true })
    recChunks = []
    recorder = new MediaRecorder(audioStream)
    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) recChunks.push(e.data)
    }
    recorder.onstop = async () => {
      const blob = new Blob(recChunks, { type: 'audio/webm' })
      await processAudio(blob)
    }
    recorder.start()
    isRecording.value = true
    recordSeconds.value = 0
    recTimer = setInterval(() => recordSeconds.value++, 1000)
    aiState.value = STATES.LISTENING
  } catch (e) {
    ElMessage.error('无法访问麦克风：' + (e.message || '权限被拒绝'))
  }
}

function stopRecording() {
  if (!recorder || recorder.state === 'inactive') return
  recorder.stop()
  isRecording.value = false
  if (recTimer) clearInterval(recTimer)
  if (audioStream) {
    audioStream.getTracks().forEach((t) => t.stop())
    audioStream = null
  }
  aiState.value = STATES.THINKING
}

async function toggleRecording() {
  if (isRecording.value) {
    stopRecording()
  } else {
    transcript.value = ''
    await startRecording()
  }
}

async function processAudio(blob) {
  aiState.value = STATES.THINKING
  try {
    const res = await transcribeAudio(blob)
    transcript.value = res.data?.text || res.data?.transcript || ''
    if (!transcript.value) ElMessage.warning('未能识别到内容，请重试')
  } catch (e) {
    ElMessage.error('语音转写失败')
  }
}

function resetRecording() {
  transcript.value = ''
  recordSeconds.value = 0
}

// ── 提交回答 ──
const submitting = ref(false)
async function doSubmit(userAnswer) {
  if (!userAnswer || !userAnswer.trim()) {
    ElMessage.warning('请先录入回答')
    return
  }
  submitting.value = true
  aiState.value = STATES.THINKING
  try {
    const res = await submitAnswer({
      interview_id: Number(interviewId.value),
      question_stem: currentQuestionText.value,
      user_answer: userAnswer,
    })
    const data = res.data || {}

    if (outlineItems.value[answeredCount.value]) {
      outlineItems.value[answeredCount.value].status = 'done'
    }
    answeredCount.value = Math.min(answeredCount.value + 1, totalQuestions.value)
    if (outlineItems.value[answeredCount.value]) {
      outlineItems.value[answeredCount.value].status = 'current'
    }

    transcript.value = ''
    textAnswer.value = ''

    if (data.is_finished) {
      ElMessage.success('面试完成，正在生成报告...')
      stopTimer()
      setTimeout(() => router.push(`/report/${interviewId.value}`), 1200)
      return
    }
    // 后端可能返回 follow_up_question（字符串）或 next_question（对象 {id, stem, category}）
    const nextQ = data.next_question
    const nextText = data.follow_up_question || (nextQ && typeof nextQ === 'object' ? nextQ.stem : nextQ)
    if (nextText) {
      aiState.value = STATES.SPEAKING
      startTypewriter(nextText, () => playTTS(nextText))
    } else {
      aiState.value = STATES.LISTENING
    }
  } catch (e) {
    ElMessage.error('提交失败，请重试')
  } finally {
    submitting.value = false
  }
}

function handleSubmit() {
  if (inputMode.value === 'voice') {
    doSubmit(transcript.value)
  } else {
    doSubmit(textAnswer.value)
  }
}

// ── 结束面试 ──
async function handleEndInterview() {
  try {
    await ElMessageBox.confirm('确定要结束本次面试吗？结束后将生成报告。', '结束面试', {
      confirmButtonText: '结束面试',
      cancelButtonText: '继续面试',
      type: 'warning',
      confirmButtonClass: 'el-button--danger',
    })
  } catch {
    return
  }
  try {
    await endInterview(interviewId.value)
    stopTimer()
    ElMessage.success('面试已结束')
    router.push(`/report/${interviewId.value}`)
  } catch (e) {
    ElMessage.error('结束失败，请重试')
  }
}

// ── 初始化 ──
async function init() {
  try {
    const res = await getInterviewStatus(interviewId.value)
    const data = res.data || {}
    position.value = data.position || data.interview?.position || '面试'
    difficulty.value = data.difficulty || data.interview?.difficulty || '中级'
    totalQuestions.value = data.total_questions || (data.outline?.length ?? 0) || 5
    answeredCount.value = data.answered_count || 0
    outlineItems.value = (data.outline_items || data.outline || []).map((it, i) => {
      const title = typeof it === 'string' ? it : it.title || it.question || `题目 ${i + 1}`
      const status =
        typeof it === 'object' && it.status
          ? it.status
          : i < answeredCount.value
          ? 'done'
          : i === answeredCount.value
          ? 'current'
          : 'pending'
      return { title, status }
    })
    if (!outlineItems.value.length) {
      outlineItems.value = Array.from({ length: totalQuestions.value }, (_, i) => ({
        title: `题目 ${i + 1}`,
        status: i < answeredCount.value ? 'done' : i === answeredCount.value ? 'current' : 'pending',
      }))
    }
    // 后端 /interview/status 返回 current_round: { round, question_id, stem, category }
    const cr = data.current_round
    const q = cr ? (cr.stem || cr.question) : (data.current_question || data.question)
    if (q) {
      aiState.value = STATES.SPEAKING
      const qText = typeof q === 'string' ? q : (q.text || q.question || q.stem || '')
      startTypewriter(qText, () => playTTS(qText))
    } else {
      aiState.value = STATES.LISTENING
    }
    startTimer()
  } catch (e) {
    ElMessage.error('加载面试状态失败')
  }
}

onMounted(init)
onUnmounted(() => {
  stopTimer()
  if (typeTimer) clearTimeout(typeTimer)
  if (recorder && recorder.state !== 'inactive') recorder.stop()
  if (audioEl) audioEl.pause()
})
</script>

<template>
  <div class="stage-page">
    <!-- 顶部状态栏 -->
    <header class="status-bar">
      <div class="bar-left">
        <div class="brand-mini">
          <span class="material-symbols-outlined filled">bolt</span>
        </div>
        <div class="position-info">
          <span class="position-label">当前岗位</span>
          <span class="position-name">{{ position }}</span>
        </div>
      </div>

      <div class="bar-center">
        <span class="material-symbols-outlined timer-icon">timer</span>
        <span class="timer-text">{{ formattedTime }}</span>
      </div>

      <div class="bar-right">
        <span class="badge badge-difficulty">
          <span class="material-symbols-outlined" style="font-size: 14px">trending_up</span>
          {{ difficulty }}
        </span>
        <span class="badge badge-progress">
          <span class="material-symbols-outlined" style="font-size: 14px">task_alt</span>
          {{ answeredCount }} / {{ totalQuestions }} · {{ progress }}%
        </span>
        <button class="btn-end" @click="handleEndInterview">
          <span class="material-symbols-outlined" style="font-size: 16px">power_settings_new</span>
          结束面试
        </button>
      </div>
    </header>

    <!-- 主体三栏 -->
    <main class="stage-main">
      <!-- 左侧：面试大纲 -->
      <aside class="panel outline-panel">
        <div class="panel-header">
          <span class="material-symbols-outlined">checklist</span>
          <span>面试大纲</span>
        </div>
        <ul class="outline-list">
          <li
            v-for="(item, idx) in outlineItems"
            :key="idx"
            class="outline-item"
            :class="item.status"
          >
            <div class="dot">
              <span v-if="item.status === 'done'" class="material-symbols-outlined">check</span>
              <span v-else-if="item.status === 'current'" class="dot-num">{{ idx + 1 }}</span>
              <span v-else class="dot-num">{{ idx + 1 }}</span>
            </div>
            <div class="outline-content">
              <div class="outline-title">{{ item.title }}</div>
              <div class="outline-state">
                {{ item.status === 'done' ? '已完成' : item.status === 'current' ? '进行中' : '待回答' }}
              </div>
            </div>
          </li>
        </ul>
      </aside>

      <!-- 中央：AI 面试官 -->
      <section class="center-area">
        <div class="question-banner">
          <span class="material-symbols-outlined banner-icon">campaign</span>
          <div class="banner-text">
            <div class="banner-label">当前问题</div>
            <div class="banner-question">{{ currentQuestionText || '正在准备下一题...' }}</div>
          </div>
        </div>

        <div class="ai-stage">
          <div class="avatar-wrap">
            <div class="avatar-glow"></div>
            <div class="avatar-ring"></div>
            <div class="avatar">
              <span class="material-symbols-outlined filled">smart_toy</span>
            </div>
            <div class="state-dots">
              <span
                class="state-dot"
                :class="{ active: aiState === STATES.SPEAKING }"
                style="--c: var(--primary)"
              ></span>
              <span
                class="state-dot"
                :class="{ active: aiState === STATES.LISTENING }"
                style="--c: var(--accent)"
              ></span>
              <span
                class="state-dot"
                :class="{ active: aiState === STATES.THINKING }"
                style="--c: var(--warning)"
              ></span>
            </div>
          </div>
          <div class="ai-state-text">{{ stateLabel }}</div>

          <div class="question-bubble">
            <div class="bubble-avatar">
              <span class="material-symbols-outlined filled">smart_toy</span>
            </div>
            <div class="bubble-body">
              {{ currentQuestionText || '请回答上方问题，系统将根据你的回答进行评分与追问。' }}
            </div>
          </div>

          <div class="wave-bars" :class="{ speaking: aiState === STATES.SPEAKING }">
            <span v-for="n in 8" :key="n" class="wave-bar" :style="{ animationDelay: n * 0.1 + 's' }"></span>
          </div>
        </div>
      </section>

      <!-- 右侧：回答区 -->
      <aside class="panel answer-panel">
        <div class="panel-header">
          <span class="material-symbols-outlined">record_voice_over</span>
          <span>我的回答</span>
        </div>

        <div class="tab-switch">
          <button
            class="tab-btn"
            :class="{ active: inputMode === 'voice' }"
            @click="inputMode = 'voice'"
          >
            <span class="material-symbols-outlined" style="font-size: 16px">mic</span>
            语音输入
          </button>
          <button
            class="tab-btn"
            :class="{ active: inputMode === 'text' }"
            @click="inputMode = 'text'"
          >
            <span class="material-symbols-outlined" style="font-size: 16px">keyboard</span>
            键盘输入
          </button>
        </div>

        <!-- 语音模式 -->
        <div v-if="inputMode === 'voice'" class="voice-mode">
          <div class="mic-wrap">
            <button
              class="mic-btn"
              :class="{ recording: isRecording }"
              @click="toggleRecording"
              :disabled="submitting"
            >
              <span class="ripple" v-if="isRecording"></span>
              <span class="ripple ripple-2" v-if="isRecording"></span>
              <span class="material-symbols-outlined filled">
                {{ isRecording ? 'stop' : 'mic' }}
              </span>
            </button>
          </div>
          <div class="mic-state">
            {{ isRecording ? '正在录音...' : transcript ? '已识别完成' : '点击麦克风开始回答' }}
          </div>
          <div class="record-time" v-if="isRecording">
            <span class="material-symbols-outlined" style="font-size: 14px">schedule</span>
            {{ formattedRecord }}
          </div>

          <div class="transcript-box">
            <div class="transcript-label">
              <span>转录文本</span>
              <button v-if="transcript" class="link-btn" @click="resetRecording">
                <span class="material-symbols-outlined" style="font-size: 14px">refresh</span>
                重录
              </button>
            </div>
            <div class="transcript-content">{{ transcript || '等待识别...' }}</div>
          </div>

          <button
            class="btn btn-primary submit-btn"
            :disabled="submitting || !transcript"
            @click="handleSubmit"
          >
            <span class="material-symbols-outlined" style="font-size: 16px">send</span>
            {{ submitting ? '提交中...' : '提交回答' }}
          </button>
        </div>

        <!-- 文字模式 -->
        <div v-else class="text-mode">
          <textarea
            v-model="textAnswer"
            class="text-area"
            placeholder="在此输入你的回答..."
            rows="8"
          ></textarea>
          <button
            class="btn btn-primary submit-btn"
            :disabled="submitting || !textAnswer.trim()"
            @click="handleSubmit"
          >
            <span class="material-symbols-outlined" style="font-size: 16px">send</span>
            {{ submitting ? '提交中...' : '提交回答' }}
          </button>
        </div>
      </aside>
    </main>
  </div>
</template>

<style scoped>
.stage-page {
  min-height: 100vh;
  background: var(--bg-base);
  position: relative;
  overflow: hidden;
}
.stage-page::before {
  content: '';
  position: fixed;
  inset: 0;
  background: radial-gradient(ellipse at top, var(--primary-glow), transparent 60%);
  opacity: 0.4;
  pointer-events: none;
  z-index: 0;
}

/* ── 顶部状态栏 ── */
.status-bar {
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
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  border-bottom: 1px solid var(--border);
}
.bar-left,
.bar-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.brand-mini {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: var(--gradient-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 4px 16px rgba(99, 102, 241, 0.4);
}
.brand-mini .material-symbols-outlined {
  font-size: 22px;
}
.position-info {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}
.position-label {
  font-size: 11px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.position-name {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
}
.bar-center {
  display: flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-mono);
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: 0.05em;
}
.timer-icon {
  font-size: 18px;
  color: var(--primary-light);
}
.badge-difficulty {
  background: rgba(245, 158, 11, 0.12);
  color: var(--warning);
  border-color: rgba(245, 158, 11, 0.3);
}
.btn-end {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 36px;
  padding: 0 16px;
  border-radius: var(--radius-sm);
  border: none;
  background: var(--danger);
  color: #fff;
  font-family: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
}
.btn-end:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 20px rgba(239, 68, 68, 0.4);
}

/* ── 主体 ── */
.stage-main {
  position: relative;
  z-index: 1;
  max-width: 1200px;
  margin: 0 auto;
  padding: 80px 24px 32px;
  display: grid;
  grid-template-columns: 260px 1fr 280px;
  gap: 24px;
  align-items: start;
}

/* ── 通用面板 ── */
.panel {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 20px;
  position: sticky;
  top: 80px;
}
.panel-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
}
.panel-header .material-symbols-outlined {
  font-size: 18px;
  color: var(--primary-light);
}

/* ── 大纲 ── */
.outline-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.outline-item {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 10px 6px;
  border-radius: var(--radius-sm);
  transition: var(--transition);
}
.outline-item:not(:last-child)::before {
  content: '';
  position: absolute;
  left: 19px;
  top: 36px;
  bottom: -8px;
  width: 2px;
  background: var(--border);
}
.outline-item.current::before {
  background: linear-gradient(var(--primary), var(--border));
}
.dot {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: transparent;
  border: 2px solid var(--border-strong);
  font-size: 12px;
  font-weight: 700;
  color: var(--text-muted);
  transition: var(--transition);
}
.outline-item.done .dot {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}
.outline-item.done .dot .material-symbols-outlined {
  font-size: 16px;
}
.outline-item.current .dot {
  background: var(--primary);
  border-color: var(--primary);
  color: #fff;
  animation: pulse 1.6s infinite;
  box-shadow: 0 0 0 0 var(--primary-glow);
}
.outline-content {
  flex: 1;
  min-width: 0;
}
.outline-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  line-height: 1.4;
  margin-bottom: 2px;
  word-break: break-word;
}
.outline-item.pending .outline-title {
  color: var(--text-secondary);
}
.outline-state {
  font-size: 11px;
  color: var(--text-muted);
}
.outline-item.done .outline-state {
  color: var(--accent);
}
.outline-item.current .outline-state {
  color: var(--primary-light);
}

/* ── 中央区域 ── */
.center-area {
  display: flex;
  flex-direction: column;
  gap: 24px;
  min-width: 0;
}
.question-banner {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 18px 20px;
  background: var(--primary-soft);
  border-left: 4px solid var(--primary);
  border-radius: var(--radius-md);
}
.banner-icon {
  font-size: 22px;
  color: var(--primary-light);
  flex-shrink: 0;
  margin-top: 2px;
}
.banner-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--primary-light);
  margin-bottom: 4px;
}
.banner-question {
  font-size: 15px;
  line-height: 1.6;
  color: var(--text-primary);
  min-height: 24px;
}

.ai-stage {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xl);
  padding: 36px 24px 28px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18px;
}
.avatar-wrap {
  position: relative;
  width: 220px;
  height: 220px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.avatar-glow {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: conic-gradient(from 0deg, #6366F1, #8B5CF6, #EC4899, #10B981, #6366F1);
  filter: blur(20px);
  opacity: 0.5;
  animation: rotate 6s linear infinite;
}
.avatar-ring {
  position: absolute;
  inset: 10px;
  border-radius: 50%;
  background: conic-gradient(from 0deg, #6366F1, #8B5CF6, #EC4899, #10B981, #6366F1);
  animation: rotate 6s linear infinite;
}
.avatar {
  position: relative;
  width: 180px;
  height: 180px;
  border-radius: 50%;
  background: var(--bg-surface);
  display: flex;
  align-items: center;
  justify-content: center;
  border: 4px solid var(--bg-surface);
  z-index: 1;
}
.avatar .material-symbols-outlined {
  font-size: 84px;
  color: var(--primary-light);
}
.state-dots {
  display: flex;
  gap: 8px;
  margin-top: 4px;
}
.state-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--c);
  opacity: 0.25;
  transition: var(--transition);
}
.state-dot.active {
  opacity: 1;
  animation: pulse 1.2s infinite;
  box-shadow: 0 0 12px var(--c);
}
.ai-state-text {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  letter-spacing: 0.04em;
}
.question-bubble {
  width: 100%;
  display: flex;
  gap: 12px;
  padding: 16px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  align-items: flex-start;
}
.bubble-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--gradient-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.bubble-avatar .material-symbols-outlined {
  font-size: 18px;
  color: #fff;
}
.bubble-body {
  flex: 1;
  font-size: 14px;
  line-height: 1.6;
  color: var(--text-primary);
}
.wave-bars {
  display: flex;
  align-items: center;
  gap: 4px;
  height: 32px;
}
.wave-bar {
  width: 4px;
  height: 100%;
  background: var(--primary);
  border-radius: 2px;
  transform-origin: center;
  transform: scaleY(0.3);
  opacity: 0.6;
}
.wave-bars.speaking .wave-bar {
  animation: wave 1s ease-in-out infinite;
  opacity: 1;
}

/* ── 右侧回答区 ── */
.answer-panel .tab-switch {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
  background: var(--bg-deep);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 4px;
  margin-bottom: 20px;
}
.tab-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px 12px;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 13px;
  font-weight: 600;
  border-radius: 6px;
  cursor: pointer;
  transition: var(--transition);
}
.tab-btn.active {
  background: var(--primary);
  color: #fff;
  box-shadow: 0 4px 12px var(--primary-glow);
}

.voice-mode {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}
.mic-wrap {
  position: relative;
  width: 140px;
  height: 140px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.mic-btn {
  position: relative;
  width: 120px;
  height: 120px;
  border-radius: 50%;
  border: none;
  background: var(--gradient-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 8px 32px var(--primary-glow);
  transition: var(--transition);
}
.mic-btn .material-symbols-outlined {
  font-size: 48px;
  color: #fff;
  z-index: 1;
}
.mic-btn:hover:not(:disabled) {
  transform: scale(1.05);
}
.mic-btn.recording {
  background: var(--danger);
  box-shadow: 0 8px 32px rgba(239, 68, 68, 0.4);
}
.mic-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.ripple {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  border: 2px solid var(--danger);
  animation: ripple 1.6s ease-out infinite;
  pointer-events: none;
}
.ripple-2 {
  animation-delay: 0.8s;
}
.mic-state {
  font-size: 13px;
  color: var(--text-secondary);
  font-weight: 600;
}
.record-time {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-family: var(--font-mono);
  font-size: 13px;
  color: var(--danger);
  font-weight: 700;
}
.transcript-box {
  width: 100%;
  background: var(--bg-deep);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px;
}
.transcript-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
  font-weight: 700;
  margin-bottom: 8px;
}
.link-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: none;
  border: none;
  color: var(--primary-light);
  font-family: inherit;
  font-size: 11px;
  cursor: pointer;
  font-weight: 600;
}
.transcript-content {
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-primary);
  min-height: 60px;
  max-height: 140px;
  overflow-y: auto;
  word-break: break-word;
}
.text-area {
  width: 100%;
  background: var(--bg-deep);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px 14px;
  color: var(--text-primary);
  font-family: inherit;
  font-size: 14px;
  line-height: 1.6;
  resize: vertical;
  min-height: 180px;
  transition: var(--transition);
}
.text-area:focus {
  outline: none;
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-glow);
}
.text-area::placeholder {
  color: var(--text-muted);
}
.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 14px;
  margin-top: 14px;
}
.submit-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  box-shadow: none;
}

/* ── 响应式 ── */
@media (max-width: 1100px) {
  .stage-main {
    grid-template-columns: 1fr;
  }
  .panel {
    position: static;
  }
  .outline-panel {
    order: 2;
  }
  .answer-panel {
    order: 3;
  }
}
@media (max-width: 640px) {
  .bar-left .position-info,
  .bar-right .badge-progress {
    display: none;
  }
  .status-bar {
    padding: 0 14px;
  }
  .stage-main {
    padding: 76px 14px 20px;
  }
  .avatar-wrap {
    width: 180px;
    height: 180px;
  }
  .avatar {
    width: 150px;
    height: 150px;
  }
  .avatar .material-symbols-outlined {
    font-size: 64px;
  }
}
</style>