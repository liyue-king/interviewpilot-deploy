<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const showMenu = ref(false)
const scrolled = ref(false)

function handleScroll() {
  scrolled.value = window.scrollY > 20
}
function handleClickOutside(e) {
  if (showMenu.value && !e.target.closest('.user-menu')) {
    showMenu.value = false
  }
}
onMounted(() => {
  document.addEventListener('click', handleClickOutside)
  window.addEventListener('scroll', handleScroll)
})
onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside)
  window.removeEventListener('scroll', handleScroll)
})

function go(path) {
  showMenu.value = false
  router.push(path)
}
function logout() {
  userStore.clearAuth()
  showMenu.value = false
  router.push('/')
}
</script>

<template>
  <nav class="app-nav" :class="{ scrolled }">
    <div class="nav-inner">
      <router-link to="/" class="brand">
        <div class="brand-icon">
          <span class="material-symbols-outlined filled">bolt</span>
        </div>
        <span class="brand-text">InterviewPilot</span>
      </router-link>

      <div class="nav-links">
        <router-link to="/" class="nav-link">首页</router-link>
        <router-link to="/pricing" class="nav-link">价格</router-link>
        <router-link to="/history" class="nav-link" v-if="userStore.isLoggedIn">历史</router-link>
      </div>

      <div class="nav-actions" v-if="userStore.isLoggedIn">
        <span v-if="userStore.isMember" class="badge badge-accent">
          <span class="material-symbols-outlined" style="font-size: 14px">workspace_premium</span>
          会员
        </span>
        <div class="user-menu" @click="showMenu = !showMenu">
          <div class="avatar">
            {{ userStore.username?.charAt(0)?.toUpperCase() || 'U' }}
          </div>
          <transition name="fade">
            <div v-if="showMenu" class="dropdown" @click.stop>
              <div class="dropdown-header">
                <div class="dropdown-name">{{ userStore.username }}</div>
                <div class="dropdown-email">{{ userStore.email || '未绑定邮箱' }}</div>
              </div>
              <button class="dropdown-item" @click="go('/dashboard')">
                <span class="material-symbols-outlined">dashboard</span>
                控制台
              </button>
              <button class="dropdown-item" @click="go('/interview/config')">
                <span class="material-symbols-outlined">play_circle</span>
                开始面试
              </button>
              <button class="dropdown-item" @click="go('/history')">
                <span class="material-symbols-outlined">history</span>
                历史记录
              </button>
              <button class="dropdown-item" @click="go('/analysis')" v-if="userStore.isAdmin">
                <span class="material-symbols-outlined">analytics</span>
                数据分析
              </button>
              <button class="dropdown-item" @click="go('/assistant')">
                <span class="material-symbols-outlined">smart_toy</span>
                AI助手
              </button>
              <button class="dropdown-item" @click="go('/orders')">
                <span class="material-symbols-outlined">receipt_long</span>
                我的订单
              </button>
              <button class="dropdown-item" @click="go('/settings')">
                <span class="material-symbols-outlined">settings</span>
                设置
              </button>
              <button class="dropdown-item" @click="go('/admin')" v-if="userStore.isAdmin">
                <span class="material-symbols-outlined">admin_panel_settings</span>
                管理后台
              </button>
              <div class="dropdown-divider"></div>
              <button class="dropdown-item danger" @click="logout">
                <span class="material-symbols-outlined">logout</span>
                退出登录
              </button>
            </div>
          </transition>
        </div>
      </div>

      <div class="nav-actions" v-else>
        <button class="btn btn-ghost nav-btn" @click="go('/login')">登录</button>
        <button class="btn btn-primary nav-btn" @click="go('/register')">免费开始</button>
      </div>
    </div>
  </nav>
</template>

<style scoped>
.app-nav {
  position: sticky;
  top: 0;
  z-index: 100;
  background: rgba(15, 20, 25, 0.6);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  border-bottom: 1px solid transparent;
  transition: var(--transition);
}
.app-nav.scrolled {
  background: rgba(11, 15, 23, 0.85);
  border-bottom-color: var(--border);
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
}

.nav-inner {
  max-width: 1200px;
  margin: 0 auto;
  padding: 14px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
}
.brand-icon {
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
.brand-icon .material-symbols-outlined { font-size: 22px; }
.brand-text {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}

.nav-links { display: flex; gap: 8px; margin-left: auto; }
.nav-link {
  padding: 8px 16px;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  transition: var(--transition);
}
.nav-link:hover { color: var(--text-primary); background: var(--bg-elevated); }
.router-link-exact-active.nav-link { color: var(--primary-light); background: var(--primary-soft); }

.nav-actions { display: flex; align-items: center; gap: 12px; }
.nav-btn { height: 38px; padding: 0 18px; font-size: 14px; }

.avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: var(--gradient-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 15px;
  color: #fff;
  cursor: pointer;
  border: 2px solid transparent;
  transition: var(--transition);
}
.avatar:hover { border-color: var(--primary-light); transform: scale(1.05); }

.dropdown {
  position: absolute;
  top: 50px;
  right: 0;
  width: 240px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  overflow: hidden;
  box-shadow: var(--shadow-lg);
  z-index: 999;
}
.dropdown-header { padding: 16px; border-bottom: 1px solid var(--border); }
.dropdown-name { font-weight: 600; color: var(--text-primary); }
.dropdown-email { font-size: 12px; color: var(--text-muted); margin-top: 4px; }
.dropdown-divider { height: 1px; background: var(--border); margin: 4px 0; }
.dropdown-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 10px 16px;
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 14px;
  cursor: pointer;
  transition: var(--transition);
  font-family: inherit;
}
.dropdown-item:hover { background: var(--bg-hover); color: var(--primary-light); }
.dropdown-item.danger:hover { background: rgba(239, 68, 68, 0.1); color: var(--danger); }
.dropdown-item .material-symbols-outlined { font-size: 18px; }

.fade-enter-active,
.fade-leave-active { transition: opacity 0.2s, transform 0.2s; }
.fade-enter-from,
.fade-leave-to { opacity: 0; transform: translateY(-8px); }

@media (max-width: 768px) {
  .nav-links { display: none; }
}
</style>
