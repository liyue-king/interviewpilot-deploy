<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { register, sendVerifyCode, checkUserExists } from '@/api'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import AppNav from '@/components/layout/AppNav.vue'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref()
const loading = ref(false)
const codeLoading = ref(false)
const countdown = ref(0)

const form = ref({
  username: '',
  email: '',
  password: '',
  confirm_password: '',
  verify_code: '',
})

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { pattern: /^[a-zA-Z_][a-zA-Z0-9_]{3,15}$/, message: '4-16位，字母/数字/下划线，不能以数字开头', trigger: 'blur' },
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, max: 20, message: '密码长度 8-20 位', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (!/[A-Z]/.test(value)) callback(new Error('密码必须包含大写字母'))
        else if (!/[a-z]/.test(value)) callback(new Error('密码必须包含小写字母'))
        else if (!/\d/.test(value)) callback(new Error('密码必须包含数字'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
  confirm_password: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (value !== form.value.password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
  verify_code: [{ required: true, message: '请输入验证码', trigger: 'blur' }],
}

async function sendCode() {
  if (!form.value.email) {
    ElMessage.warning('请先输入邮箱')
    return
  }
  // 发码前预检邮箱是否已注册，避免浪费验证码
  try {
    const ck = await checkUserExists({ email: form.value.email })
    if (ck.code === 409) {
      ElMessage.warning(ck.message || '该邮箱已被注册，可直接登录')
      return
    }
  } catch (e) {
    return  // 网络错误不继续
  }
  codeLoading.value = true
  sendVerifyCode(form.value.email)
    .then(() => {
      ElMessage.success('验证码已发送，5分钟内有效')
      countdown.value = 60
      const timer = setInterval(() => {
        countdown.value--
        if (countdown.value <= 0) clearInterval(timer)
      }, 1000)
    })
    .catch(() => {})
    .finally(() => {
      codeLoading.value = false
    })
}

function handleSubmit() {
  formRef.value?.validate((valid) => {
    if (!valid) return
    loading.value = true
    register(form.value)
      .then((res) => {
        const data = res.data
        userStore.setAuth(data.access_token, {
          id: data.user_id,
          username: data.username,
          is_admin: data.is_admin,
          is_member: data.is_member,
        })
        ElMessage.success('注册成功')
        router.push('/dashboard')
      })
      .catch(() => {})
      .finally(() => {
        loading.value = false
      })
  })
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
            <span class="material-symbols-outlined filled">rocket_launch</span>
          </div>
          <h1>创建账号</h1>
          <p>开启你的 AI 模拟面试训练</p>
        </div>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          size="large"
          class="auth-form"
          @submit.prevent="handleSubmit"
        >
          <el-form-item label="用户名" prop="username">
            <el-input v-model="form.username" placeholder="请输入用户名" size="large" />
          </el-form-item>

          <el-form-item label="邮箱" prop="email">
            <el-input v-model="form.email" placeholder="name@company.com" size="large" />
          </el-form-item>

          <el-form-item label="验证码" prop="verify_code">
            <div class="code-row">
              <el-input v-model="form.verify_code" placeholder="请输入验证码" size="large" />
              <button
                type="button"
                class="btn code-btn"
                :disabled="countdown > 0 || codeLoading"
                @click="sendCode"
              >
                {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
              </button>
            </div>
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="8-20位，含大小写字母和数字"
              show-password
              size="large"
            />
          </el-form-item>

          <el-form-item label="确认密码" prop="confirm_password">
            <el-input
              v-model="form.confirm_password"
              type="password"
              placeholder="请再次输入密码"
              show-password
              size="large"
              @keyup.enter="handleSubmit"
            />
          </el-form-item>

          <button class="btn btn-primary auth-submit" :disabled="loading" @click="handleSubmit">
            <span v-if="loading" class="spinner" style="width: 18px; height: 18px; border-width: 2px"></span>
            <span v-else>立即注册</span>
          </button>
        </el-form>

        <div class="auth-footer">
          已有账号？
          <router-link to="/login" class="auth-link">立即登录</router-link>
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
  right: -10%;
  width: 50%;
  height: 60%;
  background: radial-gradient(ellipse, var(--primary-glow), transparent 60%);
}
.glow-2 {
  bottom: -20%;
  left: -10%;
  width: 50%;
  height: 60%;
  background: radial-gradient(ellipse, rgba(16, 185, 129, 0.2), transparent 60%);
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
  background: var(--gradient-accent);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20px;
  color: #fff;
  box-shadow: 0 8px 24px rgba(16, 185, 129, 0.4);
}
.auth-logo .material-symbols-outlined {
  font-size: 30px;
}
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

:deep(.el-form-item__label) {
  color: var(--text-secondary) !important;
  font-size: 13px;
  font-weight: 600;
}

.code-row {
  display: flex;
  gap: 12px;
  width: 100%;
}
.code-row .el-input {
  flex: 1;
}
.code-btn {
  flex-shrink: 0;
  height: 40px;
  padding: 0 16px;
  font-size: 13px;
}

.auth-submit {
  width: 100%;
  height: 50px;
  font-size: 15px;
  font-weight: 700;
  margin-top: 8px;
}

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
.auth-link:hover {
  text-decoration: underline;
}
</style>
