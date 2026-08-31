<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute, onBeforeRouteLeave } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getResumeWsUrl, getHrWsUrl, synthesizeSpeech } from '@/api'

const STATES = { SPEAKING: 'speaking', LISTENING: 'listening', THINKING: 'thinking' }

const router = useRouter()
const route = useRoute()
const sessionId = computed(() => route.params.id)
const isHr = computed(() => !!route.meta.hr)

const position = ref('简历面试')
const difficulty = ref('中级')
const totalQuestions = ref(0)
const currentRound = ref(0)
const answeredCount = ref(0)
const outlineItems = ref([])
const currentQuestionText = ref('')
const aiState = ref(STATES.THINKING)
const elapsed = ref(0)
const connected = ref(false)
const wsError = ref('')

// 最近一次评分反馈
const lastScore = ref(null) // { score, feedback, action }

const progress = computed(() =>
  totalQuestions.value ? Math.round((answeredCount.value / totalQuestions.value) * 100) : 0
)
const formattedTime = computed(() => {
  const m = String(Math.floor(elapsed.value / 60)).padStart(2, '0')
  const s = String(elapsed.value % 60).padStart(2, '0')
  return `${m}:${s}`
})
const stateLabel = computed(() => ({
  [STATES.SPEAKING]: 'AI 提问中',
  [STATES.LISTENING]: '正在聆听',
  [STATES.THINKING]: '思考中',
}[aiState.value]))

// ─────────── 计时器 ───────────
let timerId = null
function startTimer() {
  stopTimer()
  timerId = setInterval(() => { elapsed.value++ }, 1000)
}
function stopTimer() {
  if (timerId) clearInterval(timerId)
  timerId = null
}

// ─────────── 打字机 ───────────
let typeTimer = null
function startTypewriter(text, cb) {
  if (typeTimer) clearTimeout(typeTimer)
  currentQuestionText.value = ''
  if (!text) { cb && cb(); return }
  let i = 0
  const tick = () => {
    if (i >= text.length) { typeTimer = null; cb && cb(); return }
    currentQuestionText.value += text[i++]
    typeTimer = setTimeout(tick, 35)
  }
  tick()
}

// ─────────── TTS 播报（Edge-TTS，走 HTTP 接口） ───────────
let audioEl = null
async function playTTS(text) {
  if (!text) return
  try {
    const res = await synthesizeSpeech(text)
    const audioBase64 = res.data?.audio
    if (audioBase64) {
      const byteChars = atob(audioBase64)
      const byteNumbers = new Array(byteChars.length)
      for (let i = 0; i < byteChars.length; i++) byteNumbers[i] = byteChars.charCodeAt(i)
      const blob = new Blob([new Uint8Array(byteNumbers)], {
        type: res.data?.format ? `audio/${res.data.format}` : 'audio/wav',
      })
      audioEl = new Audio(URL.createObjectURL(blob))
      await audioEl.play()
    }
  } catch (e) {
    console.warn('TTS 播放失败', e)
  }
}

// ─────────── WebSocket ───────────
let ws = null
let pingTimer = null
let reconnectAttempts = 0
const MAX_RECONNECT = 8
let reconnectTimer = null

function connectWs() {
  wsError.value = ''
  try {
    ws = new WebSocket((isHr.value ? getHrWsUrl : getResumeWsUrl)(sessionId.value))
  } catch (e) {
    wsError.value = '无法建立连接'
    return
  }

  ws.onopen = () => {
    connected.value = true
    reconnectAttempts = 0
    wsError.value = ''
    pingTimer = setInterval(() => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'ping' }))
      }
    }, 30000)
  }

  ws.onmessage = (event) => {
    let msg
    try { msg = JSON.parse(event.data) } catch { return }
    handleWsMessage(msg)
  }

  ws.onclose = () => {
    connected.value = false
    if (pingTimer) clearInterval(pingTimer)
    // 自动重连（指数退避：2s,4s,8s...最大 30s）
    if (reconnectAttempts < MAX_RECONNECT) {
      const delay = Math.min(2000 * Math.pow(2, reconnectAttempts), 30000)
      reconnectAttempts++
      wsError.value = `连接断开，${Math.round(delay / 1000)} 秒后自动重连...（${reconnectAttempts}/${MAX_RECONNECT}）`
      reconnectTimer = setTimeout(connectWs, delay)
    } else {
      wsError.value = '连接已断开超过重试次数，请刷新页面重试'
    }
  }

  ws.onerror = () => {
    // 错误后 onclose 会触发，这里不额外处理
  }
}

function wsSend(payload) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(payload))
    return true
  }
  return false
}

function handleWsMessage(msg) {
  if (msg.type === 'error') {
    ElMessage.error(msg.message || '服务端错误')
    aiState.value = STATES.LISTENING
    submitting.value = false
    return
  }
  if (msg.type === 'pong') return

  if (msg.type === 'question') {
    position.value = msg.position || position.value
    difficulty.value = msg.difficulty || difficulty.value
    totalQuestions.value = msg.total || totalQuestions.value
    currentRound.value = msg.round
    pushOutline(msg)
    aiState.value = STATES.SPEAKING
    startTypewriter(msg.question, () => {
      playTTS(msg.question)
      aiState.value = STATES.LISTENING
    })
    return
  }

  if (msg.type === 'answer_result') {
    submitting.value = false
    lastScore.value = {
      score: msg.score,
      feedback: msg.feedback,
      action: msg.result_action || msg.action,
    }
    if (outlineItems.value[currentRound.value - 1]) {
      outlineItems.value[currentRound.value - 1].status = 'done'
    }
    answeredCount.value = Math.min(currentRound.value, totalQuestions.value)

    if (msg.action === 'finished') {
      stopTimer()
      ElMessage.success(`面试完成！总分 ${msg.total_score?.toFixed?.(1) ?? msg.total_score} 分，正在生成报告...`)
      setTimeout(() => router.push(`/report/${msg.interview_id}`), 1500)
      return
    }

    const nq = msg.next
    if (nq) {
      currentRound.value = nq.round
      if (!nq.is_follow_up) pushOutline(nq)
      aiState.value = STATES.SPEAKING
      startTypewriter(nq.question, () => {
        playTTS(nq.question)
        aiState.value = STATES.LISTENING
      })
    }
  }
}

function pushOutline(q) {
  const title = q.question.length > 26 ? q.question.slice(0, 26) + '...' : q.question
  outlineItems.value.push({ title, status: 'current' })
}

// ─────────── 浏览器语音识别（Web Speech API） ───────────
const inputMode = ref('voice')
const isRecording = ref(false)
const transcript = ref('')
const textAnswer = ref('')
const submitting = ref(false)
const srSupported = ref(true)
let recognizer = null

function initRecognizer() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SR) {
    srSupported.value = false
    inputMode.value = 'text'
    return
  }
  recognizer = new SR()
  recognizer.lang = 'zh-CN'
  recognizer.continuous = true
  recognizer.interimResults = true

  recognizer.onresult = (e) => {
    let finalText = ''
    let interim = ''
    for (let i = 0; i < e.results.length; i++) {
      const t = e.results[i][0].transcript
      if (e.results[i].isFinal) finalText += t
      else interim += t
    }
    transcript.value = finalText + interim
  }
  recognizer.onerror = (e) => {
    isRecording.value = false
    if (e.error === 'not-allowed') {
      ElMessage.error('麦克风权限被拒绝，请改用键盘输入')
      inputMode.value = 'text'
    } else if (e.error !== 'aborted') {
      ElMessage.warning('语音识别中断，请重试')
    }
  }
  recognizer.onend = () => {
    isRecording.value = false
  }
}

function toggleRecording() {
  if (!recognizer) {
    ElMessage.warning('当前浏览器不支持语音识别，请使用键盘输入')
    inputMode.value = 'text'
    return
  }
  if (isRecording.value) {
    recognizer.stop()
    isRecording.value = false
  } else {
    transcript.value = ''
    try {
      recognizer.start()
      isRecording.value = true
      aiState.value = STATES.LISTENING
    } catch (e) {
      // 重复 start 会抛错，忽略
    }
  }
}

// ─────────── 提交 / 跳过 / 结束 ───────────
function handleSubmit() {
  const answer = inputMode.value === 'voice' ? transcript.value : textAnswer.value
  if (!answer || !answer.trim()) {
    ElMessage.warning('请先录入回答')
    return
  }
  if (isRecording.value && recognizer) {
    recognizer.stop()
    isRecording.value = false
  }
  submitting.value = true
  aiState.value = STATES.THINKING
  lastScore.value = null
  if (wsSend({ type: 'answer', text: answer.trim() })) {
    transcript.value = ''
    textAnswer.value = ''
  } else {
    submitting.value = false
  }
}

async function handleSkip() {
  try {
    await ElMessageBox.confirm(
      '跳过本题将按低分计入总分，确定跳过吗？',
      '跳过本题',
      { confirmButtonText: '确定跳过', cancelButtonText: '继续作答', type: 'warning' }
    )
  } catch { return }
  if (isRecording.value && recognizer) { recognizer.stop(); isRecording.value = false }
  submitting.value = true
  aiState.value = STATES.THINKING
  transcript.value = ''
  textAnswer.value = ''
  wsSend({ type: 'skip' })
}

async function handleEndInterview() {
  try {
    await ElMessageBox.confirm(
      '确定要结束本次面试吗？将基于已答题目生成报告。',
      '结束面试',
      { confirmButtonText: '结束面试', cancelButtonText: '继续面试', type: 'warning', confirmButtonClass: 'el-button--danger' }
    )
  } catch { return }
  stopTimer()
  wsSend({ type: 'finish' })
}

onBeforeRouteLeave((_to, _from, next) => {
  if (answeredCount.value >= totalQuestions.value || !connected.value) {
    next()
    return
  }
  const leave = window.confirm('面试仍在进行中，离开将丢失当前进度。确定离开吗？')
  next(leave)
})

const beforeUnloadHandler = (e) => {
  if (answeredCount.value < totalQuestions.value && connected.value) {
    e.preventDefault()
    e.returnValue = ''
  }
}

onMounted(() => {
  initRecognizer()
  connectWs()
  startTimer()
  window.addEventListener('beforeunload', beforeUnloadHandler)
})

onUnmounted(() => {
  stopTimer()
  if (typeTimer) clearTimeout(typeTimer)
  if (pingTimer) clearInterval(pingTimer)
  if (reconnectTimer) clearTimeout(reconnectTimer)
  if (recognizer) { try { recognizer.abort() } catch (e) {} }
  if (audioEl) audioEl.pause()
  if (ws) { try { ws.close() } catch (e) {} }
  window.removeEventListener('beforeunload', beforeUnloadHandler)
})
</script>

<template>
  <div class="stage-page">
    <header class="status-bar">
      <div class="bar-left">
        <div class="brand-mini">
          <span class="material-symbols-outlined filled">bolt</span>
        </div>
        <div class="position-info">
          <span class="position-label">{{ isHr ? '人事面试' : '简历面试' }}</span>
          <span class="position-name">{{ position }}</span>
        </div>
      </div>

      <div class="bar-center">
        <span class="material-symbols-outlined timer-icon">timer</span>
        <span class="timer-text">{{ formattedTime }}</span>
      </div>

      <div class="bar-right">
        <span class="badge badge-ws" :class="{ on: connected }">
          <span class="material-symbols-outlined" style="font-size: 14px">
            {{ connected ? 'wifi' : 'wifi_off' }}
          </span>
          {{ connected ? '已连接' : '未连接' }}
        </span>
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

    <main class="stage-main">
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
              <span v-else class="dot-num">{{ idx + 1 }}</span>
            </div>
            <div class="outline-content">
              <div class="outline-title">{{ item.title }}</div>
              <div class="outline-state">
                {{ item.status === 'done' ? '已完成' : '进行中' }}
              </div>
            </div>
          </li>
        </ul>
      </aside>

      <section class="center-area">
        <div class="question-banner">
          <span class="material-symbols-outlined banner-icon">campaign</span>
          <div class="banner-text">
            <div class="banner-label">
              第 {{ currentRound }} / {{ totalQuestions }} 题
            </div>
            <div class="banner-question">{{ currentQuestionText || '正在连接面试服务...' }}</div>
          </div>
        </div>

        <div v-if="lastScore" class="score-banner" :class="lastScore.action">
          <div class="score-num">{{ lastScore.score?.toFixed?.(0) ?? lastScore.score }}</div>
          <div class="score-info">
            <div class="score-tag">
              {{ { pass: '回答合格', next: '本题完成', fail: '回答不足', follow_up: '需要追问', skip: '已跳过' }[lastScore.action] || '评分' }}
            </div>
            <div class="score-feedback">{{ lastScore.feedback }}</div>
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
              <span class="state-dot" :class="{ active: aiState === STATES.SPEAKING }" style="--c: var(--primary)"></span>
              <span class="state-dot" :class="{ active: aiState === STATES.LISTENING }" style="--c: var(--accent)"></span>
              <span class="state-dot" :class="{ active: aiState === STATES.THINKING }" style="--c: var(--warning)"></span>
            </div>
          </div>
          <div class="ai-state-text">{{ stateLabel }}</div>
          <div class="wave-bars" :class="{ speaking: aiState === STATES.SPEAKING }">
            <span v-for="n in 8" :key="n" class="wave-bar" :style="{ animationDelay: n * 0.1 + 's' }"></span>
          </div>
        </div>
      </section>

      <aside class="panel answer-panel">
        <div class="panel-header">
          <span class="material-symbols-outlined">record_voice_over</span>
          <span>我的回答</span>
        </div>

        <div class="tab-switch">
          <button class="tab-btn" :class="{ active: inputMode === 'voice' }" @click="inputMode = 'voice'">
            <span class="material-symbols-outlined" style="font-size: 16px">mic</span>
            语音输入
          </button>
          <button class="tab-btn" :class="{ active: inputMode === 'text' }" @click="inputMode = 'text'">
            <span class="material-symbols-outlined" style="font-size: 16px">keyboard</span>
            键盘输入
          </button>
        </div>

        <div v-if="inputMode === 'voice'" class="voice-mode">
          <div v-if="!srSupported" class="sr-warn">
            当前浏览器不支持语音识别，请使用 Chrome / Edge，或切换到键盘输入
          </div>
          <div class="mic-wrap">
            <button class="mic-btn" :class="{ recording: isRecording }" @click="toggleRecording" :disabled="submitting || !srSupported">
              <span class="ripple" v-if="isRecording"></span>
              <span class="ripple ripple-2" v-if="isRecording"></span>
              <span class="material-symbols-outlined filled">{{ isRecording ? 'stop' : 'mic' }}</span>
            </button>
          </div>
          <div class="mic-state">
            {{ isRecording ? '正在识别，请说话...' : transcript ? '识别完成，可编辑后提交' : '点击麦克风开始回答' }}
          </div>

          <div class="transcript-box">
            <div class="transcript-label">
              <span>识别文本（可编辑）</span>
              <button v-if="transcript" class="link-btn" @click="transcript = ''">
                <span class="material-symbols-outlined" style="font-size: 14px">refresh</span>
                重录
              </button>
            </div>
            <textarea
              v-model="transcript"
              class="transcript-edit"
              placeholder="点击麦克风开始语音回答..."
              rows="4"
            ></textarea>
          </div>

          <button class="btn btn-primary submit-btn" :disabled="submitting || !transcript.trim()" @click="handleSubmit">
            <span class="material-symbols-outlined" style="font-size: 16px">send</span>
            {{ submitting ? '评分中...' : '提交回答' }}
          </button>
        </div>

        <div v-else class="text-mode">
          <textarea v-model="textAnswer" class="text-area" placeholder="在此输入你的回答..." rows="8"></textarea>
          <button class="btn btn-primary submit-btn" :disabled="submitting || !textAnswer.trim()" @click="handleSubmit">
            <span class="material-symbols-outlined" style="font-size: 16px">send</span>
            {{ submitting ? '评分中...' : '提交回答' }}
          </button>
        </div>

        <button class="btn-skip" :disabled="submitting" @click="handleSkip">
          <span class="material-symbols-outlined" style="font-size: 16px">skip_next</span>
          跳过本题（计低分）
        </button>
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
  border-bottom: 1px solid var(--border);
}
.bar-left, .bar-right {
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
}
.brand-mini .material-symbols-outlined { font-size: 22px; }
.position-info { display: flex; flex-direction: column; line-height: 1.2; }
.position-label {
  font-size: 11px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.position-name { font-size: 14px; font-weight: 700; color: var(--text-primary); }
.bar-center {
  display: flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-mono);
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
}
.timer-icon { font-size: 18px; color: var(--primary-light); }
.badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  border: 1px solid var(--border);
  color: var(--text-secondary);
}
.badge-ws.on { color: var(--accent); border-color: rgba(16, 185, 129, 0.3); background: rgba(16, 185, 129, 0.1); }
.badge-difficulty { background: rgba(245, 158, 11, 0.12); color: var(--warning); border-color: rgba(245, 158, 11, 0.3); }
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
.btn-end:hover { transform: translateY(-1px); box-shadow: 0 6px 20px rgba(239, 68, 68, 0.4); }

.stage-main {
  position: relative;
  z-index: 1;
  max-width: 1200px;
  margin: 0 auto;
  padding: 80px 24px 32px;
  display: grid;
  grid-template-columns: 260px 1fr 300px;
  gap: 24px;
  align-items: start;
}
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
.panel-header .material-symbols-outlined { font-size: 18px; color: var(--primary-light); }

.outline-list { list-style: none; display: flex; flex-direction: column; gap: 4px; }
.outline-item {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 10px 6px;
  border-radius: var(--radius-sm);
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
.dot {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border: 2px solid var(--border-strong);
  font-size: 12px;
  font-weight: 700;
  color: var(--text-muted);
}
.outline-item.done .dot { background: var(--accent); border-color: var(--accent); color: #fff; }
.outline-item.done .dot .material-symbols-outlined { font-size: 16px; }
.outline-item.current .dot { background: var(--primary); border-color: var(--primary); color: #fff; animation: pulse 1.6s infinite; }
.outline-content { flex: 1; min-width: 0; }
.outline-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  line-height: 1.4;
  word-break: break-word;
}
.outline-state { font-size: 11px; color: var(--text-muted); margin-top: 2px; }
.outline-item.done .outline-state { color: var(--accent); }
.outline-item.current .outline-state { color: var(--primary-light); }

.center-area { display: flex; flex-direction: column; gap: 20px; min-width: 0; }
.question-banner {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 18px 20px;
  background: var(--primary-soft);
  border-left: 4px solid var(--primary);
  border-radius: var(--radius-md);
}
.banner-icon { font-size: 22px; color: var(--primary-light); flex-shrink: 0; margin-top: 2px; }
.banner-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--primary-light);
  margin-bottom: 4px;
}
.banner-question { font-size: 15px; line-height: 1.6; color: var(--text-primary); min-height: 24px; }

.score-banner {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 18px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border);
  background: var(--bg-surface);
}
.score-banner.pass { border-color: rgba(16, 185, 129, 0.4); }
.score-banner.fail, .score-banner.skip { border-color: rgba(239, 68, 68, 0.4); }
.score-banner.follow_up { border-color: rgba(245, 158, 11, 0.4); }
.score-num {
  font-size: 32px;
  font-weight: 800;
  font-family: var(--font-mono);
  color: var(--text-primary);
  min-width: 56px;
  text-align: center;
}
.score-banner.pass .score-num { color: var(--accent); }
.score-banner.fail .score-num, .score-banner.skip .score-num { color: var(--danger); }
.score-banner.follow_up .score-num { color: var(--warning); }
.score-tag { font-size: 12px; font-weight: 700; color: var(--text-secondary); margin-bottom: 2px; }
.score-feedback { font-size: 13px; color: var(--text-primary); line-height: 1.5; }

.ai-stage {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xl);
  padding: 32px 24px 26px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}
.avatar-wrap {
  position: relative;
  width: 200px;
  height: 200px;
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
  width: 160px;
  height: 160px;
  border-radius: 50%;
  background: var(--bg-surface);
  display: flex;
  align-items: center;
  justify-content: center;
  border: 4px solid var(--bg-surface);
  z-index: 1;
}
.avatar .material-symbols-outlined { font-size: 72px; color: var(--primary-light); }
.state-dots { display: flex; gap: 8px; margin-top: 4px; }
.state-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--c); opacity: 0.25; transition: var(--transition); }
.state-dot.active { opacity: 1; animation: pulse 1.2s infinite; box-shadow: 0 0 12px var(--c); }
.ai-state-text { font-size: 13px; font-weight: 600; color: var(--text-secondary); letter-spacing: 0.04em; }
.wave-bars { display: flex; align-items: center; gap: 4px; height: 32px; }
.wave-bar {
  width: 4px;
  height: 100%;
  background: var(--primary);
  border-radius: 2px;
  transform: scaleY(0.3);
  opacity: 0.6;
}
.wave-bars.speaking .wave-bar { animation: wave 1s ease-in-out infinite; opacity: 1; }

.tab-switch {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
  background: var(--bg-deep);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 4px;
  margin-bottom: 18px;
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
.tab-btn.active { background: var(--primary); color: #fff; box-shadow: 0 4px 12px var(--primary-glow); }

.voice-mode { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.sr-warn {
  font-size: 12px;
  color: var(--warning);
  background: rgba(245, 158, 11, 0.1);
  border: 1px solid rgba(245, 158, 11, 0.3);
  border-radius: var(--radius-sm);
  padding: 8px 12px;
  line-height: 1.5;
}
.mic-wrap { position: relative; width: 120px; height: 120px; display: flex; align-items: center; justify-content: center; }
.mic-btn {
  position: relative;
  width: 100px;
  height: 100px;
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
.mic-btn .material-symbols-outlined { font-size: 40px; color: #fff; z-index: 1; }
.mic-btn:hover:not(:disabled) { transform: scale(1.05); }
.mic-btn.recording { background: var(--danger); box-shadow: 0 8px 32px rgba(239, 68, 68, 0.4); }
.mic-btn:disabled { opacity: 0.6; cursor: not-allowed; }
.ripple {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  border: 2px solid var(--danger);
  animation: ripple 1.6s ease-out infinite;
  pointer-events: none;
}
.ripple-2 { animation-delay: 0.8s; }
.mic-state { font-size: 13px; color: var(--text-secondary); font-weight: 600; }
.transcript-box { width: 100%; background: var(--bg-deep); border: 1px solid var(--border); border-radius: var(--radius-sm); padding: 12px; }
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
.transcript-edit {
  width: 100%;
  background: transparent;
  border: none;
  color: var(--text-primary);
  font-family: inherit;
  font-size: 13px;
  line-height: 1.6;
  resize: vertical;
  min-height: 80px;
}
.transcript-edit:focus { outline: none; }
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
  min-height: 160px;
}
.text-area:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 3px var(--primary-glow); }
.submit-btn { width: 100%; height: 44px; font-size: 14px; margin-top: 14px; }
.submit-btn:disabled { opacity: 0.5; cursor: not-allowed; box-shadow: none; }

.btn-skip {
  width: 100%;
  height: 40px;
  margin-top: 12px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: transparent;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: var(--transition);
}
.btn-skip:hover:not(:disabled) { color: var(--warning); border-color: var(--warning); }
.btn-skip:disabled { opacity: 0.5; cursor: not-allowed; }

@media (max-width: 1100px) {
  .stage-main { grid-template-columns: 1fr; }
  .panel { position: static; }
  .outline-panel { order: 2; }
  .answer-panel { order: 3; }
}
@media (max-width: 640px) {
  .bar-left .position-info, .bar-right .badge-progress { display: none; }
  .status-bar { padding: 0 14px; }
  .stage-main { padding: 76px 14px 20px; }
}
</style>
