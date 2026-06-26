<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login } from '@/api'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import TopNav from '@/components/layout/TopNav.vue'
import { Message, Lock, ArrowRight } from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()
const form = ref({ email: '', password: '' })
const loading = ref(false)
const showPassword = ref(false)

const rules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入有效的邮箱地址', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
  ],
}

function handleSubmit() {
  loading.value = true
  login(form.value)
    .then((res) => {
      const data = res.data
      userStore.setAuth(data.access_token, {
        id: data.user_id,
        username: data.username,
        is_admin: data.is_admin,
        is_member: data.is_member,
      })
      ElMessage.success('登录成功')
      router.push(data.is_admin ? '/admin' : '/dashboard')
    })
    .catch(() => {})
    .finally(() => { loading.value = false })
}
</script>

<template>
  <div class="auth-page">
    <TopNav />
    <div class="auth-container">
      <div class="auth-card">
        <div class="auth-header">
          <div class="auth-logo">
            <span class="material-symbols-outlined" style="font-size: 28px; color: var(--on-primary);">eco</span>
          </div>
          <h1 class="auth-title">欢迎回来</h1>
          <p class="auth-subtitle">登录后继续你的模拟面试训练</p>
        </div>

        <el-form
          :model="form"
          :rules="rules"
          label-position="top"
          size="large"
          class="auth-form"
          @submit.prevent="handleSubmit"
        >
          <el-form-item label="邮箱" prop="email">
            <el-input
              v-model="form.email"
              placeholder="name@company.com"
              :prefix-icon="Message"
            />
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              placeholder="请输入密码"
              :prefix-icon="Lock"
              show-password
            >
              <template #append>
                <a href="#" class="forgot-link" @click.prevent>忘记密码？</a>
              </template>
            </el-input>
          </el-form-item>

          <div class="remember-row">
            <el-checkbox>记住我</el-checkbox>
          </div>

          <el-button
            type="primary"
            class="auth-submit-btn"
            :loading="loading"
            @click="handleSubmit"
          >
            立即登录
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </el-form>

        <div class="auth-divider">
          <div class="auth-divider-line"></div>
          <span class="auth-divider-text">或者使用第三方账号</span>
          <div class="auth-divider-line"></div>
        </div>

        <div class="social-row">
          <button class="social-btn" type="button">
            <svg class="social-icon" viewBox="0 0 24 24" width="20" height="20">
              <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
              <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
              <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" fill="#FBBC05"/>
              <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 12-4.53z" fill="#EA4335"/>
            </svg>
            Google
          </button>
          <button class="social-btn" type="button">
            <svg class="social-icon social-icon--dark" viewBox="0 0 24 24" width="20" height="20">
              <path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.43.372.823 1.102.823 2.222 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12" fill="currentColor"/>
            </svg>
            GitHub
          </button>
        </div>

        <div class="auth-footer">
          <p>还没有账号？ <router-link to="/register" class="auth-link">立即注册</router-link></p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: var(--bg-base);
}

.auth-container {
  width: 100%;
  max-width: 420px;
}

.auth-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 40px;
  box-shadow: var(--shadow-card);
}

.auth-header {
  text-align: center;
  margin-bottom: 32px;
}

.auth-logo {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20px;
}

.auth-title {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.auth-subtitle {
  font-size: 15px;
  color: var(--text-secondary);
}

.auth-form { margin-top: 0; }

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
  margin-bottom: 20px;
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

:deep(.el-input__prefix-inner) { color: var(--text-muted); }
:deep(.el-input__suffix-inner) { color: var(--text-muted); cursor: pointer; }
:deep(.el-input-group__append) { background: transparent; border: none; padding: 0 12px; }

.remember-row { margin-bottom: 8px; }

:deep(.el-checkbox__label) {
  color: var(--text-secondary);
  font-size: 14px;
}

.auth-submit-btn {
  width: 100%;
  height: 52px;
  font-size: 15px;
  font-weight: 700;
  border-radius: 10px !important;
  margin-top: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.auth-divider {
  display: flex;
  align-items: center;
  margin: 28px 0;
  gap: 16px;
}

.auth-divider-line { flex: 1; height: 1px; background: var(--border); }
.auth-divider-text { font-size: 11px; font-weight: 600; color: var(--text-muted); letter-spacing: 0.1em; }

.social-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-bottom: 24px;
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

.social-btn:active { transform: translateY(1px); }
.social-icon { flex-shrink: 0; }
.social-icon--dark { color: var(--text-primary); }

.auth-footer {
  text-align: center;
  font-size: 14px;
  color: var(--text-secondary);
}

.auth-link {
  color: var(--primary);
  text-decoration: none;
  font-weight: 700;
}

.forgot-link {
  color: var(--primary);
  text-decoration: none;
  font-size: 13px;
  font-weight: 500;
}
</style>
