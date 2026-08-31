<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { sendForgotPasswordCode, resetPasswordByCode } from '@/api'
import { ElMessage } from 'element-plus'
import AppNav from '@/components/layout/AppNav.vue'

const router = useRouter()
const step = ref(1) // 1=输邮箱发码  2=填验证码+新密码
const email = ref('')
const codeLoading = ref(false)
const countdown = ref(0)
const submitting = ref(false)

const resetForm = ref({
  verify_code: '',
  new_password: '',
  confirm_password: '',
})

async function sendCode() {
  if (!email.value) {
    ElMessage.warning('请输入邮箱')
    return
  }
  codeLoading.value = true
  sendForgotPasswordCode(email.value)
    .then((res) => {
      ElMessage.success(res.message || '验证码已发送，5分钟内有效')
      countdown.value = 60
      const timer = setInterval(() => {
        countdown.value--
        if (countdown.value <= 0) clearInterval(timer)
      }, 1000)
      step.value = 2
    })
    .catch(() => {})
    .finally(() => { codeLoading.value = false })
}

async function handleReset() {
  if (!resetForm.value.verify_code) {
    ElMessage.warning('请输入验证码')
    return
  }
  if (resetForm.value.new_password.length < 8) {
    ElMessage.warning('密码至少 8 位')
    return
  }
  if (!/[A-Z]/.test(resetForm.value.new_password)) {
    ElMessage.warning('密码必须包含大写字母')
    return
  }
  if (!/[a-z]/.test(resetForm.value.new_password)) {
    ElMessage.warning('密码必须包含小写字母')
    return
  }
  if (!/\d/.test(resetForm.value.new_password)) {
    ElMessage.warning('密码必须包含数字')
    return
  }
  if (resetForm.value.new_password !== resetForm.value.confirm_password) {
    ElMessage.warning('两次输入的密码不一致')
    return
  }

  submitting.value = true
  resetPasswordByCode({
    email: email.value,
    verify_code: resetForm.value.verify_code,
    new_password: resetForm.value.new_password,
    confirm_password: resetForm.value.confirm_password,
  })
    .then((res) => {
      ElMessage.success(res.message || '密码重置成功')
      router.push('/login')
    })
    .catch(() => {})
    .finally(() => { submitting.value = false })
}
</script>

<template>
  <div class="auth-page">
    <AppNav />
    <div class="auth-bg">
      <div class="glow glow-1"></div>
      <div class="glow glow-2"></div>
    </div>
    <div class="auth-container">
      <div class="auth-card card-glass fade-in-up">
        <div class="auth-header">
          <div class="auth-logo">
            <span class="material-symbols-outlined filled">lock_reset</span>
          </div>
          <h1>{{ step === 1 ? '找回密码' : '重置密码' }}</h1>
          <p>{{ step === 1 ? '输入注册邮箱，我们将发送验证码' : '输入收到的验证码和新密码' }}</p>
        </div>

        <!-- Step 1: 邮箱 + 发码 -->
        <div v-if="step === 1" class="step-body">
          <el-input
            v-model="email"
            placeholder="请输入注册邮箱"
            size="large"
            class="email-input"
          />
          <button class="btn btn-primary auth-submit" :disabled="codeLoading" @click="sendCode">
            <span v-if="codeLoading" class="spinner" style="width:18px;height:18px;border-width:2px"></span>
            <span v-else>发送验证码</span>
            <span v-if="!codeLoading" class="material-symbols-outlined">mail</span>
          </button>
        </div>

        <!-- Step 2: 验证码 + 新密码 + 确认 + 提交 -->
        <div v-else class="step-body">
          <el-input
            v-model="resetForm.verify_code"
            placeholder="请输入 6 位验证码"
            size="large"
            class="field-input"
            maxlength="6"
          />
          <el-input
            v-model="resetForm.new_password"
            type="password"
            placeholder="新密码（8-20位，含大小写字母+数字）"
            size="large"
            show-password
            class="field-input"
          />
          <el-input
            v-model="resetForm.confirm_password"
            type="password"
            placeholder="确认新密码"
            size="large"
            show-password
            class="field-input"
            @keyup.enter="handleReset"
          />
          <button class="btn btn-primary auth-submit" :disabled="submitting" @click="handleReset">
            <span v-if="submitting" class="spinner" style="width:18px;height:18px;border-width:2px"></span>
            <span v-else>重置密码</span>
            <span v-if="!submitting" class="material-symbols-outlined">check</span>
          </button>

          <div class="retry-row">
            <span v-if="countdown > 0">{{ countdown }} 秒后可重新发送</span>
            <button v-else class="link-btn" @click="sendCode">重新发送验证码</button>
          </div>
        </div>

        <div class="auth-footer">
          <router-link to="/login" class="auth-link">返回登录</router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: 100vh;
  position: relative;
  overflow: hidden;
}
.auth-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
}
.glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(120px);
}
.glow-1 {
  top: -10%;
  left: -10%;
  width: 50%;
  height: 60%;
  background: radial-gradient(ellipse, var(--primary-glow), transparent 60%);
}
.glow-2 {
  bottom: -20%;
  right: -10%;
  width: 50%;
  height: 60%;
  background: radial-gradient(ellipse, rgba(236, 72, 153, 0.2), transparent 60%);
}

.auth-container {
  position: relative;
  z-index: 1;
  min-height: calc(100vh - 72px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 24px;
}
.auth-card {
  width: 100%;
  max-width: 440px;
  padding: 40px;
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
}
.auth-header {
  text-align: center;
  margin-bottom: 32px;
}
.auth-logo {
  width: 56px;
  height: 56px;
  border-radius: 16px;
  background: var(--gradient-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20px;
  color: #fff;
  box-shadow: 0 8px 24px rgba(99, 102, 241, 0.4);
}
.auth-logo .material-symbols-outlined { font-size: 30px; }
.auth-header h1 {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.auth-header p {
  font-size: 14px;
  color: var(--text-secondary);
}

.step-body {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.auth-submit {
  width: 100%;
  height: 50px;
  font-size: 15px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.retry-row {
  text-align: center;
  font-size: 13px;
  color: var(--text-muted);
}
.link-btn {
  background: none;
  border: none;
  color: var(--primary-light);
  cursor: pointer;
  font-family: inherit;
  font-size: 13px;
  font-weight: 600;
}
.link-btn:hover { text-decoration: underline; }

.auth-footer {
  text-align: center;
  font-size: 14px;
  color: var(--text-secondary);
  margin-top: 24px;
}
.auth-link {
  color: var(--primary-light);
  text-decoration: none;
  font-weight: 600;
}
.auth-link:hover { text-decoration: underline; }
</style>
