<script setup>
import { ref, nextTick, onMounted } from 'vue'
import { chatWithAssistant, getAssistantHistory, clearAssistantHistory } from '@/api'
import { ElMessage } from 'element-plus'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'

const suggestions = [
  '如何准备技术面试？',
  '常见的系统设计面试题有哪些？',
  '如何回答"你最大的缺点是什么"？',
  'STAR法则是什么？如何在面试中使用？',
]

const messages = ref([])
const inputText = ref('')
const loading = ref(false)
const chatContainer = ref(null)

async function loadHistory() {
  try {
    const res = await getAssistantHistory()
    if (res.code === 0 && res.data?.length) {
      messages.value = res.data
    }
  } catch {}
}

async function handleClearHistory() {
  try {
    await clearAssistantHistory()
    messages.value = []
    ElMessage.success('对话历史已清空')
  } catch {
    ElMessage.error('清空失败')
  }
}

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || loading.value) return
  inputText.value = ''

  messages.value.push({ role: 'user', content: text })
  loading.value = true
  await nextTick()
  scrollToBottom()

  try {
    const res = await chatWithAssistant({ query: text })
    if (res.code === 0 && res.data) {
      messages.value.push({ role: 'assistant', content: res.data.answer })
    } else {
      messages.value.push({ role: 'assistant', content: res.message || '请求失败，请重试' })
    }
  } catch {
    messages.value.push({ role: 'assistant', content: '网络错误，请检查连接后重试' })
  }
  loading.value = false
  await nextTick()
  scrollToBottom()
}

function scrollToBottom() {
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}

onMounted(() => {
  loadHistory()
})
</script>

<template>
  <div class="assistant-page">
    <TopNav />
    <main class="assistant-main">
      <section class="chat-area">
        <div class="chat-header">
          <div class="chat-header-left">
            <h2>AI 面试助手</h2>
            <p>由 DeepSeek 驱动，随时向我提问面试相关问题</p>
          </div>
          <button class="clear-btn" @click="handleClearHistory">
            <span class="material-symbols-outlined">delete_sweep</span>
            清空对话
          </button>
        </div>

        <div class="chat-messages" ref="chatContainer">
          <div v-if="messages.length === 0" class="welcome-state">
            <span class="material-symbols-outlined welcome-icon">psychology</span>
            <h3>你好！我是你的 AI 面试助手</h3>
            <p>我可以帮你：</p>
            <div class="suggestion-chips">
              <button v-for="q in suggestions" :key="q" class="chip" @click="inputText = q; sendMessage()">{{ q }}</button>
            </div>
          </div>

          <div v-for="(msg, idx) in messages" :key="idx" class="message-row" :class="msg.role">
            <div class="message-avatar">
              <span v-if="msg.role === 'assistant'" class="material-symbols-outlined">smart_toy</span>
              <span v-else class="material-symbols-outlined">person</span>
            </div>
            <div class="message-bubble">
              <div class="message-text">{{ msg.content }}</div>
            </div>
          </div>

          <div v-if="loading" class="message-row assistant">
            <div class="message-avatar">
              <span class="material-symbols-outlined">smart_toy</span>
            </div>
            <div class="message-bubble typing-bubble">
              <span class="typing-dot"></span>
              <span class="typing-dot"></span>
              <span class="typing-dot"></span>
            </div>
          </div>
        </div>

        <div class="chat-input-area">
          <div class="chat-input-row">
            <textarea
              v-model="inputText"
              class="chat-input"
              placeholder="输入你的面试问题..."
              rows="1"
              @keydown="handleKeydown"
              :disabled="loading"
            ></textarea>
            <button
              class="send-btn"
              @click="sendMessage"
              :disabled="!inputText.trim() || loading"
            >
              <span class="material-symbols-outlined">send</span>
            </button>
          </div>
        </div>
      </section>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.assistant-page {
  min-height: 100vh;
  background: var(--bg-base);
  padding-top: 72px;
}

.assistant-main {
  display: flex;
  height: calc(100vh - 72px - 48px);
  max-width: 900px;
  margin: 0 auto;
}

/* ── Chat Area ── */
.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-header {
  padding: 20px 24px 12px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.chat-header h2 {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 4px;
}

.chat-header p {
  font-size: 13px;
  color: var(--text-secondary);
  margin: 0;
}

.clear-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 14px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: 8px;
  color: var(--text-secondary);
  font-size: 13px;
  cursor: pointer;
  transition: all 0.15s;
  font-family: inherit;
  white-space: nowrap;
}
.clear-btn:hover {
  border-color: var(--danger);
  color: var(--danger);
}
.clear-btn .material-symbols-outlined {
  font-size: 16px;
}

/* ── Messages ── */
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.welcome-state {
  text-align: center;
  margin: auto;
  max-width: 480px;
}

.welcome-icon {
  font-size: 56px;
  color: var(--primary);
  margin-bottom: 16px;
}

.welcome-state h3 {
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.welcome-state p {
  color: var(--text-secondary);
  margin-bottom: 16px;
}

.suggestion-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}

.chip {
  padding: 8px 16px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 20px;
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.15s;
  font-family: inherit;
}

.chip:hover {
  border-color: var(--primary);
  color: var(--primary);
}

/* ── Message Row ── */
.message-row {
  display: flex;
  gap: 12px;
  max-width: 720px;
}

.message-row.user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-hover);
  flex-shrink: 0;
}

.message-avatar .material-symbols-outlined {
  font-size: 20px;
  color: var(--text-secondary);
}

.message-row.user .message-avatar {
  background: var(--primary);
}

.message-row.user .message-avatar .material-symbols-outlined {
  color: #fff;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  font-size: 15px;
  line-height: 1.7;
  color: var(--text-primary);
}

.message-row.user .message-bubble {
  background: var(--primary);
  color: #fff;
  border-color: var(--primary);
}

.message-text {
  white-space: pre-wrap;
  word-break: break-word;
}

/* ── Typing Indicator ── */
.typing-bubble {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 16px;
}

.typing-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--text-muted);
  animation: typing 1.4s infinite ease-in-out both;
}

.typing-dot:nth-child(1) { animation-delay: 0s; }
.typing-dot:nth-child(2) { animation-delay: 0.2s; }
.typing-dot:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing {
  0%, 80%, 100% { opacity: 0.2; transform: scale(0.8); }
  40% { opacity: 1; transform: scale(1); }
}

/* ── Input ── */
.chat-input-area {
  padding: 16px 24px;
  border-top: 1px solid var(--border);
}

.chat-input-row {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 8px 8px 8px 16px;
}

.chat-input-row:focus-within {
  border-color: var(--primary);
  box-shadow: 0 0 0 2px rgba(79, 70, 229, 0.1);
}

.chat-input {
  flex: 1;
  border: none;
  outline: none;
  resize: none;
  font-size: 15px;
  color: var(--text-primary);
  background: transparent;
  font-family: inherit;
  line-height: 1.5;
  min-height: 24px;
  max-height: 120px;
}

.chat-input::placeholder { color: var(--text-muted); }

.send-btn {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  border: none;
  background: var(--primary);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: opacity 0.2s;
  flex-shrink: 0;
}

.send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.send-btn .material-symbols-outlined { font-size: 20px; }

@media (max-width: 768px) {
  .chat-messages { padding: 16px; }
  .chat-input-area { padding: 12px 16px; }
}
</style>
