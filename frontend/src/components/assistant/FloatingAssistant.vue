<script setup>
import { ref, nextTick, watch } from 'vue'
import { chatWithAssistant, clearAssistantHistory } from '@/api'
import { ElMessage } from 'element-plus'

const open = ref(false)
const messages = ref([])
const input = ref('')
const sending = ref(false)
const chatBody = ref(null)

function toggle() { open.value = !open.value }

async function send() {
  const text = input.value.trim()
  if (!text || sending.value) return
  messages.value.push({ role: 'user', content: text })
  input.value = ''
  sending.value = true
  try {
    const res = await chatWithAssistant({ query: text })
    messages.value.push({ role: 'assistant', content: res.data?.answer || '（助手未响应）' })
  } catch (e) {
    messages.value.push({ role: 'assistant', content: '抱歉，助手暂时不可用，请稍后再试。' })
  } finally {
    sending.value = false
    await nextTick()
    if (chatBody.value) chatBody.value.scrollTop = chatBody.value.scrollHeight
  }
}

async function clearChat() {
  messages.value = []
  try { await clearAssistantHistory() } catch (e) {}
}
</script>

<template>
  <div class="fa-root">
    <!-- FAB 按钮 -->
    <button class="fa-fab" :class="{ open }" @click="toggle" title="AI 面试助手">
      <span v-if="!open" class="material-symbols-outlined">smart_toy</span>
      <span v-else class="material-symbols-outlined">close</span>
    </button>

    <!-- 聊天面板 -->
    <Transition name="fa-slide">
      <div v-if="open" class="fa-panel">
        <div class="fa-header">
          <div class="fa-header-left">
            <span class="material-symbols-outlined">smart_toy</span>
            <span class="fa-title">AI 面试助手</span>
          </div>
          <button class="fa-clear" @click="clearChat" title="清空对话">
            <span class="material-symbols-outlined">delete</span>
          </button>
        </div>

        <div ref="chatBody" class="fa-body">
          <div v-if="messages.length === 0" class="fa-empty">
            <span class="material-symbols-outlined">forum</span>
            <p>我是你的 AI 面试助手</p>
            <p class="fa-empty-sub">可以问我简历分析、面试技巧、复盘建议</p>
          </div>
          <div v-for="(m, i) in messages" :key="i" class="fa-msg" :class="m.role">
            <div class="fa-avatar">
              <span class="material-symbols-outlined filled">{{ m.role === 'assistant' ? 'smart_toy' : 'person' }}</span>
            </div>
            <div class="fa-bubble">{{ m.content }}</div>
          </div>
          <div v-if="sending" class="fa-msg assistant">
            <div class="fa-avatar"><span class="material-symbols-outlined filled">smart_toy</span></div>
            <div class="fa-bubble typing"><span></span><span></span><span></span></div>
          </div>
        </div>

        <div class="fa-footer">
          <input
            v-model="input"
            class="fa-input"
            placeholder="输入消息..."
            :disabled="sending"
            @keyup.enter="send"
          />
          <button class="fa-send" :disabled="!input.trim() || sending" @click="send">
            <span class="material-symbols-outlined">send</span>
          </button>
        </div>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.fa-root { position: fixed; bottom: 28px; right: 28px; z-index: 9999; }

.fa-fab {
  width: 54px; height: 54px; border-radius: 50%; border: none;
  background: var(--gradient-primary); color: #fff;
  display: flex; align-items: center; justify-content: center; cursor: pointer;
  box-shadow: 0 6px 28px rgba(99,102,241,0.45); transition: all 0.25s;
  position: relative; z-index: 2;
}
.fa-fab:hover { transform: scale(1.08); box-shadow: 0 8px 36px rgba(99,102,241,0.6); }
.fa-fab.open { background: var(--bg-surface); border: 2px solid var(--border); color: var(--text-primary); }
.fa-fab .material-symbols-outlined { font-size: 26px; }

.fa-panel {
  position: absolute; bottom: 68px; right: 0;
  width: 380px; max-height: 520px; background: var(--bg-surface);
  border: 1px solid var(--border); border-radius: var(--radius-lg);
  box-shadow: 0 16px 48px rgba(0,0,0,0.5); display: flex; flex-direction: column; overflow: hidden;
}

.fa-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 14px 16px; border-bottom: 1px solid var(--border);
}
.fa-header-left { display: flex; align-items: center; gap: 8px; }
.fa-header-left .material-symbols-outlined { color: var(--primary-light); font-size: 22px; }
.fa-title { font-size: 14px; font-weight: 700; color: var(--text-primary); }
.fa-clear {
  background: none; border: none; color: var(--text-muted); cursor: pointer; padding: 4px;
  border-radius: 4px; display: flex;
}
.fa-clear:hover { color: var(--danger); }

.fa-body { flex: 1; overflow-y: auto; padding: 12px 16px; display: flex; flex-direction: column; gap: 12px; max-height: 340px; }
.fa-empty { text-align: center; padding: 32px 0; color: var(--text-muted); }
.fa-empty .material-symbols-outlined { font-size: 40px; opacity: 0.4; display: block; margin-bottom: 8px; }
.fa-empty p { font-size: 13px; margin: 2px 0; }
.fa-empty-sub { font-size: 12px; opacity: 0.7; }

.fa-msg { display: flex; gap: 8px; align-items: flex-start; }
.fa-msg.user { flex-direction: row-reverse; }
.fa-avatar {
  width: 28px; height: 28px; border-radius: 50%; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: var(--bg-deep); color: var(--text-secondary);
}
.fa-msg.user .fa-avatar { background: var(--primary); color: #fff; }
.fa-avatar .material-symbols-outlined { font-size: 16px; }

.fa-bubble {
  max-width: 75%; padding: 8px 12px; border-radius: 12px;
  font-size: 13px; line-height: 1.6; color: var(--text-primary);
  background: var(--bg-deep); white-space: pre-wrap; word-break: break-word;
}
.fa-msg.user .fa-bubble { background: var(--primary-soft); }

.typing { display: flex; gap: 4px; align-items: center; padding: 12px 16px !important; }
.typing span { width: 6px; height: 6px; border-radius: 50%; background: var(--text-muted); animation: typeBounce 1.2s infinite; }
.typing span:nth-child(2) { animation-delay: 0.2s; }
.typing span:nth-child(3) { animation-delay: 0.4s; }
@keyframes typeBounce { 0%,60%,100% { transform: translateY(0); } 30% { transform: translateY(-6px); } }

.fa-footer { display: flex; gap: 8px; padding: 10px 16px; border-top: 1px solid var(--border); }
.fa-input {
  flex: 1; background: var(--bg-deep); border: 1px solid var(--border); border-radius: var(--radius-sm);
  padding: 8px 12px; color: var(--text-primary); font-family: inherit; font-size: 13px; outline: none;
}
.fa-input:focus { border-color: var(--primary); }
.fa-send {
  width: 36px; height: 36px; border-radius: 8px; border: none; background: var(--primary);
  color: #fff; display: flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0;
}
.fa-send:disabled { opacity: 0.4; cursor: not-allowed; }
.fa-send .material-symbols-outlined { font-size: 18px; }

.fa-slide-enter-active { transition: all 0.3s ease; }
.fa-slide-leave-active { transition: all 0.2s ease; }
.fa-slide-enter-from { opacity: 0; transform: translateY(12px) scale(0.96); }
.fa-slide-leave-to { opacity: 0; transform: translateY(8px) scale(0.98); }
</style>
