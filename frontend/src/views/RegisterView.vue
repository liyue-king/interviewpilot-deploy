<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { register, sendVerifyCode, checkUserExists } from '@/api'
import { ElMessage } from 'element-plus'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { User, Message, Lock } from '@element-plus/icons-vue'

const router = useRouter()
const form = ref({
  username: '',
  email: '',
  password: '',
  confirm_password: '',
  verify_code: '',
})
const loading = ref(false)
const termsAccepted = ref(false)
const codeSent = ref(false)
const sendCodeLoading = ref(false)
const countdown = ref(0)
const usernameError = ref('')
const emailError = ref('')
let countdownTimer = null
let usernameCheckTimer = null
let emailCheckTimer = null
onUnmounted(() => {
  if (countdownTimer) clearInterval(countdownTimer)
  if (usernameCheckTimer) clearTimeout(usernameCheckTimer)
  if (emailCheckTimer) clearTimeout(emailCheckTimer)
})

function checkUsername() {
  const val = form.value.username?.trim()
  if (!val) { usernameError.value = ''; return }
  clearTimeout(usernameCheckTimer)
  usernameCheckTimer = setTimeout(() => {
    checkUserExists({ username: val })
      .then((res) => {
        usernameError.value = res.code === 409 ? res.message : ''
      })
      .catch(() => {})
  }, 500)
}

function checkEmail() {
  const val = form.value.email?.trim()
  if (!val) { emailError.value = ''; return }
  clearTimeout(emailCheckTimer)
  emailCheckTimer = setTimeout(() => {
    checkUserExists({ email: val })
      .then((res) => {
        emailError.value = res.code === 409 ? res.message : ''
      })
      .catch(() => {})
  }, 500)
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { pattern: /^[a-zA-Z_][a-zA-Z0-9_]{3,15}$/, message: '用户名4-16位，字母/数字/下划线，不能以数字开头', trigger: 'blur' },
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { pattern: /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z0-9]{8,20}$/, message: '密码8-20位，必须包含大小写字母和数字', trigger: 'blur' },
  ],
  confirm_password: [
    { required: true, message: '请确认密码', trigger: 'blur' },
  ],
}

function handleSendCode() {
  if (!form.value.email) { ElMessage.warning('请先输入邮箱'); return }
  sendCodeLoading.value = true
  sendVerifyCode(form.value.email)
    .then(() => {
      codeSent.value = true
      ElMessage.success('验证码已发送，请查收邮箱')
      countdown.value = 60
      if (countdownTimer) clearInterval(countdownTimer)
      countdownTimer = setInterval(() => {
        countdown.value--
        if (countdown.value <= 0) { clearInterval(countdownTimer); countdownTimer = null }
      }, 1000)
    })
    .catch(() => {})
    .finally(() => { sendCodeLoading.value = false })
}

async function handleSubmit() {
  if (!termsAccepted.value) { ElMessage.warning('请先同意服务条款和隐私政策'); return }
  if (form.value.password !== form.value.confirm_password) { ElMessage.error('两次输入的密码不一致'); return }
  if (!form.value.verify_code) { ElMessage.warning('请输入邮箱验证码'); return }
  loading.value = true
  register(form.value)
    .then(() => {
      ElMessage.success('注册成功，请登录')
      router.push('/login')
    })
    .catch((err) => {
      const msg = err?.response?.data?.detail || '注册失败，请重试'
      ElMessage.error(msg)
    })
    .finally(() => { loading.value = false })
}

// Password strength
const passwordStrength = ref(0)
function getPasswordStrength(val) {
  if (!val) return 0
  let s = 0
  if (val.length >= 8) s++
  if (/[a-z]/.test(val) && /[A-Z]/.test(val)) s++
  if (/\d/.test(val)) s++
  return s
}
</script>

<template>
  <div class="auth-page">
    <TopNav />
    <main class="auth-main">
      <!-- Brand Header -->
      <header class="auth-brand">
        <div class="auth-logo-large">
          <span class="material-symbols-outlined filled" style="font-size: 32px; color: var(--primary);">eco</span>
        </div>
        <h1 class="auth-title">创建账户</h1>
        <p class="auth-subtitle">开始你的面试训练之旅</p>
      </header>

      <!-- Form Card -->
      <div class="auth-card">
        <el-form
          :model="form"
          :rules="rules"
          label-position="top"
          size="large"
          class="auth-form"
          @submit.prevent="handleSubmit"
        >
          <el-form-item label="用户名" prop="username" :error="usernameError">
            <el-input v-model="form.username" placeholder="例如：interview_pro" :prefix-icon="User" @blur="checkUsername" @input="usernameError = ''" />
          </el-form-item>

          <el-form-item label="邮箱" prop="email" :error="emailError">
            <el-input v-model="form.email" placeholder="name@company.com" :prefix-icon="Message" @blur="checkEmail" @input="emailError = ''" />
          </el-form-item>

          <el-form-item label="邮箱验证码" prop="verify_code" class="verify-code-item">
            <div class="email-row">
              <el-input
                v-model="form.verify_code"
                placeholder="请输入6位验证码"
                maxlength="6"
                class="verify-code-input email-input"
              />
              <el-button
                class="send-code-btn"
                :loading="sendCodeLoading"
                :disabled="countdown > 0 || !form.email"
                @click="handleSendCode"
                size="small"
              >
                {{ countdown > 0 ? `${countdown}s后重发` : '发送验证码' }}
              </el-button>
            </div>
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              placeholder="••••••••"
              type="password"
              show-password
              @input="passwordStrength = getPasswordStrength(form.password)"
              :prefix-icon="Lock"
            />
            <!-- Password Strength -->
            <div class="strength-bars">
              <div class="strength-bar" :class="{
                'bar-weak': passwordStrength >= 1,
                'bar-mid': passwordStrength >= 2,
                'bar-strong': passwordStrength >= 3,
              }"></div>
              <div class="strength-bar" :class="{
                'bar-mid': passwordStrength >= 2,
                'bar-strong': passwordStrength >= 3,
              }"></div>
              <div class="strength-bar" :class="{ 'bar-strong': passwordStrength >= 3 }"></div>
            </div>
          </el-form-item>

          <el-form-item label="确认密码" prop="confirm_password">
          <el-input
              v-model="form.confirm_password"
              placeholder="••••••••"
              :prefix-icon="Lock"
              type="password"
              show-password
          />
          </el-form-item>
          <div class="terms-row">
            <el-checkbox v-model="termsAccepted">
              <span class="terms-text">我同意 <a href="#" class="terms-link">服务条款</a> 和 <a href="#" class="terms-link">隐私政策</a>。</span>
            </el-checkbox>
          </div>

          <el-button
            type="primary"
            class="auth-submit-btn"
            :loading="loading"
            @click="handleSubmit"
          >
            立即注册
            <span class="material-symbols-outlined" style="font-size: 18px;">arrow_forward</span>
          </el-button>
        </el-form>

        <!-- Social Divider -->
        <div class="auth-divider">
          <div class="auth-divider-line"></div>
          <span class="auth-divider-text">或通过以下方式继续</span>
          <div class="auth-divider-line"></div>
        </div>

        <!-- Social Buttons -->
        <div class="social-row">
          <button class="social-btn">
            <svg class="social-icon" viewBox="0 0 24 24" width="20" height="20">
              <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
              <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
              <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" fill="#FBBC05"/>
              <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 12-4.53z" fill="#EA4335"/>
            </svg>
            Google
          </button>
          <button class="social-btn">
            <svg class="social-icon social-icon--dark" viewBox="0 0 24 24" width="20" height="20">
              <path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.43.372.823 1.102.823 2.222 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12" fill="currentColor"/>
            </svg>
            GitHub
          </button>
        </div>
      </div>

      <!-- Footer Link -->
      <footer class="auth-footer">
        <p>已有账户？ <router-link to="/login" class="auth-link">立即登录</router-link></p>
      </footer>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.auth-page {
  min-height: 100vh;
  background: var(--bg-base);
  padding-top: 72px;
}

.auth-main {
  max-width: 480px;
  margin: 0 auto;
  padding: 32px 24px;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* Brand */
.auth-brand {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.auth-logo-large {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: var(--bg-card);
  border: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow-card);
  animation: subtle-bounce 3s ease-in-out infinite;
}

@keyframes subtle-bounce {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-8px); }
}

.auth-title {
  font-size: 32px;
  font-weight: 700;
  color: var(--text-primary);
}

.auth-subtitle {
  font-size: 16px;
  color: var(--text-secondary);
}

/* Card */
.auth-card {
  background: var(--bg-card);
  padding: 32px;
  border-radius: 16px;
  border: 1px solid var(--border);
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* Form */
.auth-form {
  margin-top: 0;
}

:deep(.el-form-item--large .el-form-item__label) {
  padding-left: 12px !important;
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  margin-bottom: 0 !important;
}

:deep(.el-form-item) {
  margin-bottom: 20px !important;
  margin-left: 0 !important;
  padding-left: 0 !important;
}

:deep(.el-form-item__content) {
  margin-left: 0 !important;
  padding-left: 0 !important;
}

:deep(.el-input__wrapper) {
  background: var(--bg-card) !important;
  border: 1px solid var(--border) !important;
  border-radius: 10px !important;
  box-shadow: none !important;
  padding: 4px 12px;
  transition: all 0.2s ease;
}

:deep(.el-input__wrapper.is-focus) {
  border-color: var(--primary) !important;
  box-shadow: 0 0 0 2px rgba(74, 124, 89, 0.15) !important;
}

:deep(.el-input__inner) {
  color: var(--text-primary);
  font-size: 15px;
  height: 44px;
}

:deep(.el-input__inner::placeholder) {
  color: var(--text-muted);
}

:deep(.el-input__prefix-inner) {
  color: var(--text-muted);
}

:deep(.el-input__suffix-inner) {
  color: var(--text-muted);
  cursor: pointer;
}

:deep(.verify-code-input .el-input__wrapper) {
  letter-spacing: 4px;
}

:deep(.verify-code-input .el-input__inner) {
  letter-spacing: 4px;
  font-size: 18px;
  text-align: center;
}

/* Email Row */
.email-row {
  display: flex;
  gap: 10px;
  align-items: center;
}

.email-input { flex: 1; }

.send-code-btn {
  height: 42px;
  min-width: 110px;
  border: 1px solid var(--border) !important;
  background: var(--bg-card) !important;
  color: var(--primary) !important;
  border-radius: 10px !important;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.2s;
  white-space: nowrap;
}

.send-code-btn:hover:not(:disabled) {
  background: var(--primary-light) !important;
  border-color: var(--primary) !important;
}

.send-code-btn:disabled {
  color: var(--text-muted) !important;
}

/* Password Strength */
.strength-bars {
  display: flex;
  gap: 4px;
  margin-top: 8px;
  height: 4px;
}

.strength-bar {
  flex: 1;
  border-radius: 999px;
  background: var(--border);
  transition: background-color 0.3s;
}

.bar-weak { background: var(--danger); }
.bar-mid { background: var(--accent); }
.bar-strong { background: var(--primary); }

/* Terms */
.terms-row {
  margin: 0;
}

:deep(.el-checkbox__label) {
  color: var(--text-secondary);
  font-size: 13px;
}

.terms-link {
  color: var(--primary);
  text-decoration: none;
  font-weight: 600;
}

.terms-link:hover { text-decoration: underline; }

/* Submit */
.auth-submit-btn {
  width: 100%;
  height: 48px;
  font-size: 15px;
  font-weight: 700;
  border-radius: 10px !important;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.auth-submit-btn:hover {
  background: var(--primary-dark) !important;
}

/* Divider */
.auth-divider {
  display: flex;
  align-items: center;
  gap: 16px;
  margin: 0;
}

.auth-divider-line {
  flex: 1;
  height: 1px;
  background: var(--border);
}

.auth-divider-text {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-muted);
  letter-spacing: 0.1em;
}

/* Social */
.social-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.social-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 44px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--bg-card);
  color: var(--text-secondary);
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  font-family: inherit;
}

.social-btn:hover {
  background: var(--bg-hover);
  border-color: var(--primary);
  color: var(--primary);
}

.social-btn:active {
  transform: translateY(1px);
}

.social-icon--dark {
  color: var(--text-primary);
}

/* Footer */
.auth-footer {
  text-align: center;
  font-size: 15px;
  color: var(--text-secondary);
}

.auth-link {
  color: var(--primary);
  text-decoration: none;
  font-weight: 700;
}

.auth-link:hover {
  text-decoration: underline;
}
</style>
