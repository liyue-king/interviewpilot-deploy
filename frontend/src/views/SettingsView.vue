<script setup>
import { ref, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { User, Bell, Microphone, ChatDotRound, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { changePassword, sendVerifyCode } from '@/api'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const activeSection = ref('account')

const navItems = [
  { id: 'account', label: '账户', icon: 'User' },
  { id: 'notifications', label: '通知', icon: 'Bell' },
  { id: 'voice', label: '语音', icon: 'Microphone' },
  { id: 'interview-prefs', label: '面试偏好', icon: 'ChatDotRound' },
  { id: 'security', label: '安全', icon: 'Lock' },
]

const notifications = ref([
  { key: 'email_report', label: '邮件报告', desc: '面试完成后自动发送分析结果', checked: true },
  { key: 'interview_remind', label: '面试提醒', desc: '在开始前 15 分钟提醒你', checked: true },
  { key: 'learning_suggest', label: '学习建议', desc: '根据薄弱点给出学习清单', checked: false },
])

const voiceMode = ref('voice')
const ttsSpeed = ref(2)
const defaultDifficulty = ref('中级')
const defaultPersonality = ref('coach')

const showPwdDialog = ref(false)
const pwdForm = ref({ email: '', oldPassword: '', newPassword: '', confirmPassword: '' })
const pwdVerifyCode = ref('')
const pwdSendCodeLoading = ref(false)
const pwdCountdown = ref(0)
let pwdCountdownTimer = null
const pwdLoading = ref(false)

onUnmounted(() => { if (pwdCountdownTimer) clearInterval(pwdCountdownTimer) })

function scrollToSection(id) {
  activeSection.value = id
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function saveChanges() {
  ElMessage.success('设置已保存')
}

function openPwdDialog() {
  pwdForm.value = { email: userStore.email || '', oldPassword: '', newPassword: '', confirmPassword: '' }
  pwdVerifyCode.value = ''
  pwdCountdown.value = 0
  if (pwdCountdownTimer) { clearInterval(pwdCountdownTimer); pwdCountdownTimer = null }
  showPwdDialog.value = true
}

function closePwdDialog() {
  showPwdDialog.value = false
}

function sendPwdVerifyCode() {
  if (!pwdForm.value.email) {
    ElMessage.warning('请先绑定邮箱')
    return
  }
  pwdSendCodeLoading.value = true
  sendVerifyCode(pwdForm.value.email)
    .then(() => {
      ElMessage.success('验证码已发送')
      pwdCountdown.value = 60
      if (pwdCountdownTimer) clearInterval(pwdCountdownTimer)
      pwdCountdownTimer = setInterval(() => {
        pwdCountdown.value--
        if (pwdCountdown.value <= 0) {
          clearInterval(pwdCountdownTimer)
          pwdCountdownTimer = null
        }
      }, 1000)
    })
    .catch(() => {})
    .finally(() => { pwdSendCodeLoading.value = false })
}

async function submitPwdChange() {
  if (!pwdForm.value.oldPassword || !pwdForm.value.newPassword || !pwdForm.value.confirmPassword) {
    ElMessage.warning('请填写完整信息')
    return
  }
  if (pwdForm.value.newPassword !== pwdForm.value.confirmPassword) {
    ElMessage.error('两次输入的新密码不一致')
    return
  }
  if (!pwdVerifyCode.value) {
    ElMessage.warning('请输入验证码')
    return
  }
  pwdLoading.value = true
  try {
    await changePassword({
      old_password: pwdForm.value.oldPassword,
      new_password: pwdForm.value.newPassword,
      confirm_password: pwdForm.value.confirmPassword,
      verify_code: pwdVerifyCode.value,
    })
    ElMessage.success('密码修改成功')
    closePwdDialog()
    userStore.clearAuth()
    router.push('/login')
  } catch {}
  finally { pwdLoading.value = false }
}
</script>

<template>
  <div class="settings-page">
    <TopNav />
    <main class="settings-main">
      <div class="layout">
        <aside class="sidebar">
          <div class="sidebar-nav">
            <button
              v-for="item in navItems"
              :key="item.id"
              class="sidebar-btn"
              :class="{ active: activeSection === item.id }"
              @click="scrollToSection(item.id)"
            >
              <el-icon><component :is="item.icon" /></el-icon>
              <span>{{ item.label }}</span>
            </button>
          </div>
        </aside>

        <section class="content">
          <header class="head">
            <div class="eyebrow">个人偏好</div>
            <h1>设置</h1>
            <p>这里的所有文案和操作都已经恢复成可读状态。</p>
          </header>

          <section class="panel" id="account">
            <div class="panel-head">
              <el-icon><User /></el-icon>
              <h2>账户</h2>
            </div>
            <div class="account-grid">
              <div class="avatar-box">
                <div class="avatar">{{ userStore.username?.charAt(0)?.toUpperCase() || 'U' }}</div>
              </div>
              <div class="fields">
                <el-form label-position="top" size="large">
                  <el-form-item label="用户名">
                    <el-input :model-value="userStore.username || '未设置'" disabled />
                  </el-form-item>
                  <el-form-item label="邮箱">
                    <el-input :model-value="userStore.email || '未绑定'" disabled />
                  </el-form-item>
                </el-form>
              </div>
            </div>
          </section>

          <section class="panel" id="notifications">
            <div class="panel-head">
              <el-icon><Bell /></el-icon>
              <h2>通知</h2>
            </div>
            <div class="stack">
              <div v-for="n in notifications" :key="n.key" class="item">
                <div>
                  <strong>{{ n.label }}</strong>
                  <p>{{ n.desc }}</p>
                </div>
                <el-switch v-model="n.checked" />
              </div>
            </div>
          </section>

          <section class="panel" id="voice">
            <div class="panel-head">
              <el-icon><Microphone /></el-icon>
              <h2>语音</h2>
            </div>
            <div class="two-col">
              <el-form label-position="top" size="large">
                <el-form-item label="交互模式">
                  <el-select v-model="voiceMode">
                    <el-option label="语音问答" value="voice" />
                    <el-option label="按住说话" value="push-to-talk" />
                    <el-option label="仅文本" value="text" />
                  </el-select>
                </el-form-item>
                <el-form-item label="TTS 速度">
                  <el-slider v-model="ttsSpeed" :marks="{ 1: '慢', 2: '中', 3: '快' }" :step="1" />
                </el-form-item>
              </el-form>
              <div class="test-card">
                <el-icon :size="46"><Microphone /></el-icon>
                <p>麦克风测试</p>
                <span>检查设备权限和输入状态</span>
                <el-button size="small" round>开始测试</el-button>
              </div>
            </div>
          </section>

          <section class="panel" id="interview-prefs">
            <div class="panel-head">
              <el-icon><ChatDotRound /></el-icon>
              <h2>面试偏好</h2>
            </div>
            <div class="prefs-grid">
              <el-form label-position="top" size="large">
                <el-form-item label="默认难度">
                  <el-select v-model="defaultDifficulty">
                    <el-option label="初级" value="初级" />
                    <el-option label="中级" value="中级" />
                    <el-option label="高级" value="高级" />
                  </el-select>
                </el-form-item>
              </el-form>
              <div class="persona">
                <button class="persona-card" :class="{ active: defaultPersonality === 'coach' }" @click="defaultPersonality = 'coach'">
                  <strong>教练型</strong>
                  <span>鼓励、引导、一步步拆解问题</span>
                </button>
                <button class="persona-card" :class="{ active: defaultPersonality === 'strict' }" @click="defaultPersonality = 'strict'">
                  <strong>严格型</strong>
                  <span>追问细节、强调准确性和深度</span>
                </button>
              </div>
            </div>
          </section>

          <section class="panel" id="security">
            <div class="panel-head">
              <el-icon><Lock /></el-icon>
              <h2>安全</h2>
            </div>
            <div class="stack">
              <div class="item">
                <div>
                  <strong>修改密码</strong>
                  <p>通过邮箱验证码验证后修改登录密码</p>
                </div>
                <el-button size="small" round @click="openPwdDialog">修改</el-button>
              </div>
              <div class="item danger">
                <div>
                  <strong>账户退出</strong>
                  <p>清除本地登录状态并返回登录页</p>
                </div>
                <el-button type="danger" size="small" round @click="userStore.clearAuth(); router.push('/login')">退出登录</el-button>
              </div>
            </div>
          </section>

          <div class="save-row">
            <el-button round @click="router.push('/dashboard')">取消</el-button>
            <el-button type="primary" round @click="saveChanges">保存更改</el-button>
          </div>
        </section>
      </div>
    </main>
    <SiteFooter />

    <el-dialog v-model="showPwdDialog" title="修改密码" width="440px" :close-on-click-modal="false">
      <el-form label-position="top" size="large">
        <el-form-item label="邮箱">
          <el-input :model-value="pwdForm.email" disabled />
        </el-form-item>
        <el-form-item label="验证码">
          <div class="code-row">
            <el-input v-model="pwdVerifyCode" placeholder="请输入 6 位验证码" maxlength="6" />
            <el-button :loading="pwdSendCodeLoading" :disabled="pwdCountdown > 0" @click="sendPwdVerifyCode">
              {{ pwdCountdown > 0 ? `${pwdCountdown}s 后重发` : '发送验证码' }}
            </el-button>
          </div>
        </el-form-item>
        <el-form-item label="旧密码">
          <el-input v-model="pwdForm.oldPassword" type="password" placeholder="请输入旧密码" />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="pwdForm.newPassword" type="password" placeholder="8-20 位，包含大小写字母和数字" />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="pwdForm.confirmPassword" type="password" placeholder="再次输入新密码" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="closePwdDialog">取消</el-button>
        <el-button type="primary" :loading="pwdLoading" @click="submitPwdChange">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.settings-page { min-height: 100vh; background: var(--bg-base); padding-top: 72px; padding-bottom: 48px; }
.settings-main { max-width: 1200px; margin: 0 auto; padding: 24px; }
.layout { display: grid; grid-template-columns: 260px 1fr; gap: 18px; }
.sidebar { position: sticky; top: 96px; height: fit-content; }
.sidebar-nav { padding: 8px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; box-shadow: var(--shadow-card); display: grid; gap: 6px; }
.sidebar-btn { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border: 0; background: transparent; border-radius: 12px; color: var(--text-secondary); cursor: pointer; text-align: left; }
.sidebar-btn.active { background: var(--primary-light); color: var(--primary); }
.content { display: grid; gap: 18px; }
.head .eyebrow { color: var(--primary); font-size: 12px; text-transform: uppercase; letter-spacing: .12em; font-weight: 700; }
.head h1 { font-size: 32px; margin-top: 8px; color: var(--text-primary); }
.head p { margin-top: 8px; color: var(--text-secondary); }
.panel { padding: 22px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; box-shadow: var(--shadow-card); }
.panel-head { display: flex; align-items: center; gap: 10px; padding-bottom: 14px; margin-bottom: 16px; border-bottom: 1px solid var(--border-light); }
.panel-head h2 { font-size: 18px; color: var(--text-primary); }
.account-grid, .two-col, .prefs-grid { display: grid; gap: 18px; }
.account-grid { grid-template-columns: 180px 1fr; }
.avatar-box { display: flex; justify-content: center; }
.avatar { width: 108px; height: 108px; border-radius: 28px; background: var(--primary); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 40px; font-weight: 700; }
.stack { display: grid; gap: 10px; }
.item { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 16px 18px; background: var(--bg-base); border: 1px solid var(--border); border-radius: 12px; }
.item strong { display: block; color: var(--text-primary); font-size: 15px; }
.item p { margin-top: 4px; color: var(--text-secondary); font-size: 13px; }
.item.danger { background: var(--danger-light); }
.two-col { grid-template-columns: 1fr 1fr; }
.test-card, .persona-card { border-radius: 14px; border: 1px solid var(--border); background: var(--bg-base); }
.test-card { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; padding: 24px; text-align: center; }
.test-card p { color: var(--text-primary); font-weight: 600; }
.test-card span { color: var(--text-secondary); font-size: 13px; }
.prefs-grid { grid-template-columns: 1fr 1fr; }
.persona { display: grid; gap: 10px; }
.persona-card { padding: 16px; text-align: left; cursor: pointer; }
.persona-card.active { border-color: var(--primary); background: var(--primary-light); }
.persona-card strong { display: block; color: var(--text-primary); }
.persona-card span { display: block; margin-top: 6px; color: var(--text-secondary); font-size: 13px; line-height: 1.6; }
.save-row { display: flex; justify-content: flex-end; gap: 12px; }
.code-row { display: grid; grid-template-columns: 1fr auto; gap: 10px; }
@media (max-width: 1024px) {
  .layout, .account-grid, .two-col, .prefs-grid { grid-template-columns: 1fr; }
  .sidebar { position: static; }
}
</style>
