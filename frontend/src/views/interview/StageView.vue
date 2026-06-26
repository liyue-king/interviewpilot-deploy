<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { submitAnswer, endInterview, transcribeAudio, synthesizeSpeech, getInterviewStatus } from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import {
  Monitor, DataAnalysis, Timer, ChatDotRound, VideoPause,
  SwitchButton, Microphone, EditPen, RefreshRight,
} from '@element-plus/icons-vue'


const outlineItems = computed(() => {
  const items = []
  const revealed = Math.max(roundNumber.value, questionTitles.value.filter(Boolean).length)
  for (let i = 1; i <= revealed; i++) {
    let status = 'pending'
    if (i < roundNumber.value) status = 'done'
    else if (i === roundNumber.value) status = 'current'
    const title = questionTitles.value[i-1] || `第 ${i} 题`
    items.push({ index: i, title, status })
  }
  return items
})

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const interviewId = ref(route.params.id)
const position = ref('')
const difficulty = ref('')
const timerDisplay = ref('00:00')

const STATES = {
  SPEAKING: 'speaking',
  LISTENING: 'listening',
  THINKING: 'thinking',
}

const currentState = ref(STATES.SPEAKING)
const speechContent = ref('')
const currentQuestion = ref(null)
const roundNumber = ref(1)
const totalRounds = ref(10)
const questionTitles = ref([])
const loadingInitial = ref(true)

const answerMode = ref('voice')
const textAnswer = ref('')
const voiceStatus = ref('按住说话')
const isRecording = ref(false)
const transcription = ref('')
const recordDuration = ref('00:00')
const isTranscribing = ref(false)

const MAX_DURATION_SECONDS = 25 * 60 // 25分钟

let timerInterval = null
let totalSeconds = 0
let autoEnded = false

function startTimer() {
  totalSeconds = 0
  autoEnded = false
  timerInterval = setInterval(() => {
    totalSeconds++
    const mins = Math.floor(totalSeconds / 60).toString().padStart(2, '0')
    const secs = (totalSeconds % 60).toString().padStart(2, '0')
    timerDisplay.value = `${mins}:${secs}`
    if (totalSeconds >= MAX_DURATION_SECONDS && !autoEnded) {
      autoEnded = true
      ElMessage.warning('面试时间已到，正在自动结束...')
      autoEndInterview()
    }
  }, 1000)
}

async function autoEndInterview() {
  try {
    stopTimer()
    await endInterview(parseInt(interviewId.value))
    router.push(`/interview/complete?id=${interviewId.value}`)
  } catch {
    router.push(`/interview/complete?id=${interviewId.value}`)
  }
}

function stopTimer() {
  clearInterval(timerInterval)
  timerInterval = null
}

let mediaRecorder = null
let audioChunks = []
let currentAudio = null
let recordInterval = null
let recordSeconds = 0
let typeTimer = null
let typewriterIndex = 0

function startTypewriter(text) {
  speechContent.value = ''
  typewriterIndex = 0
  clearInterval(typeTimer)
  typeTimer = setInterval(() => {
    if (typewriterIndex < text.length) {
      speechContent.value += text.charAt(typewriterIndex)
      typewriterIndex++
    } else {
      clearInterval(typeTimer)
    }
  }, 50)
}

const bars = ref([12, 18, 8, 24, 15, 28, 10, 20])
let visualizerTimer = null

function startVisualizer() {
  clearInterval(visualizerTimer)
  visualizerTimer = setInterval(() => {
    if (currentState.value === STATES.SPEAKING) {
      bars.value = bars.value.map(() => Math.floor(Math.random() * 25) + 5)
    } else {
      bars.value = bars.value.map(() => 4)
    }
  }, 100)
}

async function startRecording() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    mediaRecorder = new MediaRecorder(stream)
    audioChunks = []
    mediaRecorder.ondataavailable = (event) => {
      if (event.data.size > 0) audioChunks.push(event.data)
    }
    mediaRecorder.onstop = async () => {
      const audioBlob = new Blob(audioChunks, { type: 'audio/webm' })
      await processAudio(audioBlob)
      stream.getTracks().forEach(track => track.stop())
    }
    mediaRecorder.start(100)
    isRecording.value = true
    voiceStatus.value = '正在收音...'
    currentState.value = STATES.LISTENING
    transcription.value = ''
    recordSeconds = 0
    updateRecordDuration()
    recordInterval = setInterval(() => {
      recordSeconds++
      updateRecordDuration()
    }, 1000)
  } catch (err) {
    console.error('录音失败:', err)
    ElMessage.error('无法访问麦克风，请检查权限设置')
    isRecording.value = false
    voiceStatus.value = '按住说话'
  }
}

function stopRecording() {
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop()
  }
  isRecording.value = false
  voiceStatus.value = '按住说话'
  clearInterval(recordInterval)
}

function updateRecordDuration() {
  const m = Math.floor(recordSeconds / 60).toString().padStart(2, '0')
  const s = (recordSeconds % 60).toString().padStart(2, '0')
  recordDuration.value = `${m}:${s}`
}

async function processAudio(audioBlob) {
  isTranscribing.value = true
  voiceStatus.value = '正在识别...'
  try {
    const res = await transcribeAudio(audioBlob)
    if (res.code === 0 && res.data) {
      transcription.value = res.data.text || ''
      voiceStatus.value = '识别完成'
    } else {
      voiceStatus.value = '识别失败'
      ElMessage.error(res.message || '语音识别失败')
    }
  } catch (e) {
    console.error('语音识别失败:', e)
    voiceStatus.value = '识别失败'
    ElMessage.error('语音识别失败')
  } finally {
    isTranscribing.value = false
  }
}

async function playTTS(text) {
  if (!text || !text.trim()) return
  try {
    if (currentAudio) { currentAudio.pause(); currentAudio = null }
    const res = await synthesizeSpeech(text)
    if (res.code === 0 && res.data && res.data.audio) {
      const audioData = atob(res.data.audio)
      const arrayBuffer = new ArrayBuffer(audioData.length)
      const view = new Uint8Array(arrayBuffer)
      for (let i = 0; i < audioData.length; i++) view[i] = audioData.charCodeAt(i)
      const blob = new Blob([arrayBuffer], { type: 'audio/wav' })
      const url = URL.createObjectURL(blob)
      currentAudio = new Audio(url)
      currentAudio.onended = () => URL.revokeObjectURL(url)
      await currentAudio.play()
    }
  } catch (e) { console.error('TTS播放失败:', e) }
}

async function submitAnswerAction() {
  if (answerMode.value === 'text') {
    if (!textAnswer.value.trim()) { ElMessage.warning('请输入回答内容'); return }
    await doSubmit(textAnswer.value)
  } else {
    if (!transcription.value.trim()) { ElMessage.warning('未检测到有效回答，请先录音'); return }
    await doSubmit(transcription.value)
  }
}

async function doSubmit(userAnswer) {
  if (!currentQuestion.value?.stem) return
  currentState.value = STATES.THINKING
  speechContent.value = '面试官正在思考...'
  try {
    const res = await submitAnswer({
      interview_id: parseInt(interviewId.value),
      question_stem: currentQuestion.value.stem,
      user_answer: userAnswer,
    })
    if (res.code !== 0) {
      ElMessage.error(res.message || '提交失败')
      currentState.value = STATES.LISTENING
      speechContent.value = '请开始回答...'
      return
    }
    const data = res.data
    ElMessage.success(`本轮得分: ${data.total_score}`)
    if (data.is_finished) {
      router.push(`/interview/complete?id=${interviewId.value}`)
    } else if (data.next_question) {
      currentQuestion.value = data.next_question
      roundNumber.value = data.next_round
      questionTitles.value[data.next_round - 1] = data.next_question.stem?.slice(0, 20) || `第 ${data.next_round} 题`
      currentState.value = STATES.SPEAKING
      startTypewriter(data.next_question.stem)
      await playTTS(data.next_question.stem)
    } else if (data.follow_up_question) {
      currentQuestion.value = { id: 0, stem: data.follow_up_question, category: '' }
      roundNumber.value = data.next_round
      questionTitles.value[data.next_round - 1] = data.follow_up_question?.slice(0, 20) || `第 ${data.next_round} 题`
      currentState.value = STATES.SPEAKING
      startTypewriter(data.follow_up_question)
      await playTTS(data.follow_up_question)
    } else {
      currentState.value = STATES.LISTENING
      speechContent.value = '请开始回答...'
    }
  } catch (e) {
    console.error('提交失败:', e)
    ElMessage.error('提交失败，请重试')
    currentState.value = STATES.LISTENING
    speechContent.value = '请开始回答...'
  }
}

async function onHoldStart() { await startRecording() }
function onHoldEnd() { stopRecording() }
function reRecord() {
  transcription.value = ''
  recordDuration.value = '00:00'
  voiceStatus.value = '按住说话'
  ElMessage.info('已清除，请重新录音')
}

async function handleEndInterview() {
  try {
    await ElMessageBox.confirm('确定要结束本次面试吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await endInterview(parseInt(interviewId.value))
    router.push(`/interview/complete?id=${interviewId.value}`)
  } catch {}
}

function handlePause() { ElMessage.info('面试已暂停') }

async function initInterview() {
  try {
    const res = await getInterviewStatus(parseInt(interviewId.value))
    if (res.code === 0 && res.data) {
      const d = res.data
      position.value = d.position || ''
      difficulty.value = d.difficulty || ''
      totalRounds.value = d.total_rounds || 10
      questionTitles.value = d.question_titles || []
      if (d.current_round) {
        currentQuestion.value = d.current_round
        roundNumber.value = d.current_round.round || 1
      }
    }
  } catch { /* use defaults */ }
  if (!currentQuestion.value) {
    currentQuestion.value = { id: 0, stem: '面试即将开始，请准备...', category: '' }
  }
  currentState.value = STATES.SPEAKING
  startTypewriter(currentQuestion.value.stem)
  startVisualizer()
  startTimer()
  playTTS(currentQuestion.value.stem)
  loadingInitial.value = false
}

onMounted(() => {
  initInterview()
})

onBeforeUnmount(() => {
  clearInterval(typeTimer)
  clearInterval(visualizerTimer)
  clearInterval(recordInterval)
  stopTimer()
  if (currentAudio) { currentAudio.pause(); currentAudio = null }
})
</script>

<template>
  <div class="interview-page">
    <!-- Status Bar -->
    <div class="status-bar">
      <div class="status-inner">
        <div class="status-left">
          <span class="brand">InterviewPilot</span>
          <div class="divider-v"></div>
          <div>
            <span class="status-label">当前职位</span>
            <span class="status-value">{{ position }}</span>
          </div>
        </div>
        <div class="status-center">
          <span class="material-symbols-outlined" style="color: var(--primary); font-size: 16px;">timer</span>
          <span class="timer-value">{{ timerDisplay }}</span>
        </div>
        <div class="status-right">
          <div class="status-badge">
            <span class="material-symbols-outlined" style="font-size: 16px;">flag</span>
            <span>难度: {{ difficulty }}</span>
          </div>
          <div class="status-badge">
            <span class="material-symbols-outlined" style="font-size: 16px;">assignment</span>
            <span>进度: {{ roundNumber }} / {{ totalRounds }}</span>
          </div>
          <button class="end-btn" @click="handleEndInterview">结束面试</button>
        </div>
      </div>
    </div>

    <!-- Main Stage -->
    <main class="interview-main">
      <!-- Left: Outline -->
      <aside class="panel-left">
        <div class="outline-card">
          <div class="outline-header">
            <span class="outline-title">面试大纲</span>
              <span class="material-symbols-outlined" style="cursor:pointer; font-size:18px; color: var(--text-secondary);">menu_open</span>
          </div>
    <ul class="outline-list">
      <li
        v-for="item in outlineItems"
        :key="item.index"
        class="outline-item"
        :class="{
          'outline-done': item.status === 'done',
          'outline-current': item.status === 'current',
          'outline-pending': item.status === 'pending'
        }"
      >
        <span class="outline-dot" :class="{ 'outline-dot-active': item.status === 'current' }">
          <template v-if="item.status === 'done'">
            <span class="material-symbols-outlined filled" style="font-size: 12px;">check</span>
          </template>
          <template v-else>
            {{ item.index }}
          </template>
        </span>
        <span>{{ item.title }}</span>
      </li>
    </ul>
    <!-- 思考状态等保持不变 -->
  </div>
      </aside>

      <!-- Center: Avatar & Question -->
      <section class="avatar-area">
        <!-- Question Banner -->
        <div class="question-banner">
          <span class="material-symbols-outlined filled" style="color: var(--primary); font-size: 20px;">help_center</span>
          <div>
            <span class="question-label">当前题目</span>
            <p class="question-text">{{ currentQuestion?.stem || '加载中...' }}</p>
          </div>
        </div>

        <!-- Avatar -->
        <div class="avatar-wrapper">
          <div class="avatar-circle">
            <div class="avatar-img">
              <span class="avatar-initial">A</span>
            </div>
          </div>
          <div class="status-dot" :class="{
            'dot-speaking': currentState === STATES.SPEAKING,
            'dot-listening': currentState === STATES.LISTENING,
            'dot-thinking': currentState === STATES.THINKING,
          }"></div>
        </div>

        <!-- Speech Bubble -->
        <div class="speech-bubble">
          <p class="speech-text">{{ speechContent }}</p>
          <div class="bubble-tail"></div>
        </div>

        <!-- Audio Visualizer -->
        <div class="visualizer" :style="{ opacity: currentState === STATES.SPEAKING ? 0.8 : 0.2 }">
          <div v-for="(h, i) in bars" :key="i" class="visualizer-bar" :style="{ height: `${h}px` }"></div>
        </div>
      </section>

      <!-- Right: Response -->
      <aside class="panel-right">
        <div class="response-tabs">
          <button class="tab-btn" :class="{ active: answerMode === 'voice' }" @click="answerMode = 'voice'">
            <span class="material-symbols-outlined">mic</span>
            语音回答
          </button>
          <button class="tab-btn" :class="{ active: answerMode === 'text' }" @click="answerMode = 'text'">
            <span class="material-symbols-outlined">edit</span>
            键盘输入
          </button>
        </div>

        <div class="response-content">
          <!-- Voice Mode -->
          <div v-show="answerMode === 'voice'" class="mode-view">
            <div class="voice-center">
              <button
                class="mic-btn"
                :class="{ active: isRecording }"
                @mousedown="onHoldStart"
                @mouseup="onHoldEnd"
                @mouseleave="onHoldEnd"
                @touchstart.prevent="onHoldStart"
                @touchend.prevent="onHoldEnd"
                :disabled="isTranscribing"
              >
                <span class="material-symbols-outlined filled">{{ isRecording ? 'mic' : 'mic_off' }}</span>
              </button>
              <p class="voice-status" :class="{ active: isRecording }">{{ voiceStatus }}</p>
            </div>

            <div class="transcription-box">
              <span class="transcription-label">实时转录：</span>
              <p class="transcription-text">
                <span v-if="isTranscribing" class="transcribing-indicator">正在识别中...</span>
                <template v-else>{{ transcription || '等待语音输入...' }}</template>
              </p>
            </div>

            <div class="voice-footer">
              <div class="voice-timer">
                <span v-if="isRecording" class="recording-dot"></span>
                {{ recordDuration }}
              </div>
              <button class="re-record-btn" @click="reRecord">
                <span class="material-symbols-outlined" style="font-size: 16px;">refresh</span>
                重录
              </button>
            </div>

            <el-button type="primary" class="submit-btn" size="large" :disabled="!transcription || isTranscribing" @click="submitAnswerAction">
              提交回答
            </el-button>
          </div>

          <!-- Text Mode -->
          <div v-show="answerMode === 'text'" class="mode-view">
            <div class="text-area-wrapper">
              <textarea
                v-model="textAnswer"
                class="text-area"
                placeholder="在这里输入您的回答..."
                maxlength="5000"
              ></textarea>
              <span class="char-count">{{ textAnswer.length }} / 5000</span>
            </div>
            <el-button type="primary" class="submit-btn" size="large" @click="submitAnswerAction">
              提交回答
            </el-button>
          </div>
        </div>
      </aside>
    </main>
  </div>
</template>

<style scoped>
.interview-page {
  background: var(--bg-base);
  min-height: 100vh;
  overflow: hidden;
}

/* ── Status Bar ── */
.status-bar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 50;
  height: 56px;
  display: flex;
  align-items: center;
  background: transparent;
}

.status-inner {
  max-width: 1200px;
  margin: 0 auto;
  width: 100%;
  padding: 0 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.status-left {
  display: flex;
  align-items: center;
  gap: 24px;
}

.brand {
  font-size: 20px;
  font-weight: 700;
  color: var(--primary);
}

.divider-v {
  width: 1px;
  height: 20px;
  background: var(--border);
}

.status-label {
  display: block;
  font-size: 11px;
  color: var(--text-secondary);
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.status-value {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.status-center {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 16px;
  background: var(--bg-card);
  border-radius: 999px;
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}

.timer-value {
  font-family: var(--font-mono);
  font-size: 14px;
  font-weight: 700;
  color: var(--primary);
}

.status-right {
  display: flex;
  align-items: center;
  gap: 24px;
}

.status-badge {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-secondary);
}

.end-btn {
  background: var(--danger);
  color: white;
  border: none;
  padding: 6px 16px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.2s;
}

.end-btn:hover { opacity: 0.85; }

/* ── Main Layout ── */
.interview-main {
  display: flex;
  gap: 24px;
  padding: 80px 24px 24px;
  max-width: 1200px;
  margin: 0 auto;
  height: calc(100vh - 56px);
}

/* ── Left Panel ── */
.panel-left {
  width: 260px;
  flex-shrink: 0;
}

.outline-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px;
  box-shadow: var(--shadow-card);
  height: 100%;
  display: flex;
  flex-direction: column;
}

.outline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.outline-title {
  font-size: 12px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  font-weight: 700;
}

.outline-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0;
}

.outline-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  font-size: 14px;
  color: var(--text-secondary);
  position: relative;
  padding-bottom: 20px;
}

.outline-item:last-child {
  padding-bottom: 0;
}

/* 连接线 */
.outline-item::after {
  content: '';
  position: absolute;
  left: 10px;
  top: 22px;
  width: 1.5px;
  height: calc(100% - 22px);
  background: var(--border);
}

.outline-item.outline-done::after {
  background: var(--primary);
}

.outline-item:last-child::after {
  display: none;
}

.outline-current {
  color: var(--primary);
  font-weight: 600;
}

.outline-dot {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  position: relative;
  z-index: 1;
  transition: all 0.3s ease;
  font-size: 11px;
  font-weight: 700;
}

.outline-done .outline-dot {
  background: var(--primary);
  color: white;
}

.outline-dot-active {
  background: var(--primary);
  color: white;
  box-shadow: 0 0 0 4px rgba(74,124,89,0.15);
}

.outline-pending .outline-dot {
  width: 22px;
  height: 22px;
  border: 2px solid var(--border);
  background: var(--bg-card);
  color: var(--text-muted);
  font-size: 10px;
}

.outline-item span:last-child {
  flex: 1;
  line-height: 22px;
}

.ai-thinking {
  margin-top: auto;
  padding-top: 24px;
  border-top: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.loading-dot {
  width: 8px;
  height: 8px;
  background-color: var(--primary);
  border-radius: 50%;
  display: inline-block;
  animation: dot-bounce 1.4s infinite ease-in-out both;
}

.loading-dot:nth-child(1) { animation-delay: -0.32s; }
.loading-dot:nth-child(2) { animation-delay: -0.16s; }

.ai-thinking p {
  font-size: 13px;
  color: var(--primary);
  font-weight: 500;
  font-style: italic;
}

/* ── Center Avatar ── */
.avatar-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  position: relative;
}

/* Question Banner */
.question-banner {
  position: absolute;
  top: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 100%;
  max-width: 600px;
  padding: 0 16px;
}

.question-banner {
  background: var(--primary-light);
  border-left: 4px solid var(--primary);
  border-radius: 0 12px 12px 0;
  padding: 12px 16px;
  display: flex;
  gap: 12px;
  align-items: flex-start;
  box-shadow: var(--shadow-sm);
}

.question-label {
  font-size: 11px;
  color: var(--primary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-weight: 700;
  display: block;
  margin-bottom: 4px;
}

.question-text {
  font-size: 15px;
  color: var(--text-primary);
  line-height: 1.5;
}

/* Avatar */
.avatar-wrapper {
  position: relative;
  margin-top: 48px;
}

.avatar-circle {
  width: 180px;
  height: 180px;
  border-radius: 50%;
  border: 4px solid var(--bg-card);
  box-shadow: var(--shadow-hover);
  overflow: hidden;
  background: var(--bg-base);
  animation: breathe 8s ease-in-out infinite;
}

@keyframes breathe {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.03); }
}

.avatar-img {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  background: var(--bg-base);
  display: flex;
  align-items: center;
  justify-content: center;
}

.avatar-initial {
  font-size: 48px;
  font-weight: 700;
  color: var(--primary);
}

.status-dot {
  position: absolute;
  bottom: 4px;
  left: 50%;
  transform: translateX(-50%);
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 4px solid var(--bg-card);
  box-shadow: var(--shadow-sm);
}

.dot-speaking {
  background: var(--accent);
  animation: pulse-green 3s infinite ease-in-out;
}

.dot-listening {
  background: var(--info);
  animation: pulse-green 3s infinite ease-in-out;
}

.dot-thinking {
  background: var(--primary);
  animation: pulse-green 3s infinite ease-in-out;
}

/* Speech Bubble */
.speech-bubble {
  margin-top: 24px;
  max-width: 500px;
}

.speech-text {
  font-size: 16px;
  line-height: 1.7;
  color: var(--text-primary);
  min-height: 48px;
  padding: 20px 24px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: var(--shadow-card);
  position: relative;
}

.bubble-tail {
  position: absolute;
  top: -8px;
  left: 50%;
  transform: translateX(-50%) rotate(45deg);
  width: 16px;
  height: 16px;
  background: var(--bg-card);
  border-top: 1px solid var(--border);
  border-left: 1px solid var(--border);
}

/* Visualizer */
.visualizer {
  margin-top: 24px;
  display: flex;
  align-items: flex-end;
  gap: 4px;
  height: 24px;
  transition: opacity 0.3s;
}

.visualizer-bar {
  width: 4px;
  background: var(--primary);
  border-radius: 2px;
  transition: height 0.1s ease;
}

/* ── Right Panel ── */
.panel-right {
  width: 280px;
  flex-shrink: 0;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.response-tabs {
  display: flex;
  border-bottom: 1px solid var(--border);
}

.tab-btn {
  flex: 1;
  padding: 14px 8px;
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  transition: all 0.2s;
  border-bottom: 2px solid transparent;
  font-family: inherit;
}

.tab-btn.active {
  color: var(--primary);
  border-bottom-color: var(--primary);
  background: var(--primary-light);
}

.tab-btn:hover:not(.active) {
  color: var(--text-primary);
}

.response-content {
  flex: 1;
  padding: 20px;
  display: flex;
  flex-direction: column;
}

.mode-view {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.voice-center {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
}

.mic-btn {
  width: 100px;
  height: 100px;
  border-radius: 50%;
  background: var(--bg-card);
  border: 2px solid var(--primary);
  color: var(--primary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  box-shadow: var(--shadow-sm);
}

.mic-btn:hover {
  background: var(--primary-light);
}

.mic-btn.active {
  background: var(--primary);
  color: white;
  transform: scale(0.95);
}

.mic-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.voice-status {
  font-size: 13px;
  color: var(--text-muted);
}

.voice-status.active {
  color: var(--primary);
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.transcription-box {
  min-height: 100px;
  border-radius: 10px;
  padding: 12px;
  background: var(--bg-base);
  border: 1px solid var(--border);
  overflow-y: auto;
  margin-bottom: 12px;
}

.transcription-label {
  font-size: 12px;
  color: var(--primary);
  font-weight: 600;
  display: block;
  margin-bottom: 8px;
}

.transcription-text {
  font-size: 14px;
  color: var(--text-secondary);
  line-height: 1.4;
}

.transcribing-indicator {
  color: var(--primary);
  animation: pulse 1.5s infinite;
}

.voice-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.voice-timer {
  display: flex;
  align-items: center;
  gap: 6px;
  font-family: var(--font-mono);
  font-size: 14px;
  color: var(--text-primary);
}

.recording-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--danger);
  animation: pulse 1.5s infinite;
}

.re-record-btn {
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 13px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  transition: color 0.2s;
  font-family: inherit;
}

.re-record-btn:hover { color: var(--text-primary); }

.text-area-wrapper {
  flex: 1;
  position: relative;
  margin-bottom: 12px;
}

.text-area {
  width: 100%;
  height: 100%;
  min-height: 200px;
  background: var(--bg-base);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 16px;
  color: var(--text-primary);
  font-size: 14px;
  font-family: inherit;
  resize: none;
  outline: none;
  transition: border-color 0.2s;
}

.text-area:focus {
  border-color: var(--primary);
}

.text-area::placeholder {
  color: var(--text-muted);
}

.char-count {
  position: absolute;
  bottom: 8px;
  right: 12px;
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--text-muted);
}

.submit-btn {
  width: 100%;
  height: 44px !important;
  font-size: 15px !important;
  font-weight: 600 !important;
  border-radius: 10px !important;
}

@media (max-width: 1024px) {
  .interview-main {
    flex-direction: column;
    padding: 72px 16px 16px;
    height: auto;
  }
  .panel-left,
  .panel-right {
    width: 100%;
  }
  .status-inner {
    padding: 0 16px;
  }
  .status-right {
    display: none;
  }
}
</style>
