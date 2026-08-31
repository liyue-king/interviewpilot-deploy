<template>
  <header class="nav-header">
    <div class="nav-inner">
      <router-link to="/" class="logo">
        <span class="material-symbols-outlined filled" style="color: var(--primary)">eco</span>
        <span class="logo-text">InterviewPilot</span>
      </router-link>

      <nav class="nav-links">
        <router-link to="/dashboard" class="nav-link" active-class="active">概览</router-link>
        <router-link to="/history" class="nav-link" active-class="active">历史</router-link>
        <router-link to="/analysis" class="nav-link" active-class="active">分析</router-link>
        <router-link to="/orders" class="nav-link" active-class="active">订单</router-link>
        <router-link to="/assistant" class="nav-link" active-class="active">AI助手</router-link>
        <router-link to="/settings" class="nav-link" active-class="active">设置</router-link>
        <router-link v-if="userStore.isAdmin" to="/admin" class="nav-link" active-class="active">管理</router-link>
      </nav>

      <div class="nav-actions">
        <!-- 会员徽章 -->
        <span v-if="userStore.isMember" class="member-badge" title="已开通会员">
          <span class="material-symbols-outlined" style="font-size:16px;">verified_user</span>
          会员
        </span>
        <span v-else class="user-badge" title="普通用户">
          <span class="material-symbols-outlined" style="font-size:16px;">person</span>
          普通用户
        </span>
        <button class="icon-btn" title="通知">
          <span class="material-symbols-outlined">notifications</span>
        </button>
        <div class="user-avatar" @click="showMenu = !showMenu">
          {{ userStore.username?.charAt(0)?.toUpperCase() || 'U' }}
          <Teleport to="body">
            <div v-if="showMenu" class="user-dropdown" @click.stop>
              <div class="dropdown-header">
                <span class="dropdown-name">{{ userStore.username }}</span>
                <span class="dropdown-email">{{ userStore.email }}</span>
                <span v-if="userStore.isMember" class="dropdown-badge-member">会员</span>
              </div>
              <div class="dropdown-menu">
                <router-link v-if="userStore.isAdmin" to="/admin" class="dropdown-item" @click="showMenu = false">
                  <span class="material-symbols-outlined">admin_panel_settings</span> 管理后台
                </router-link>
                <router-link to="/settings" class="dropdown-item" @click="showMenu = false">
                  <span class="material-symbols-outlined">settings</span> 账户设置
                </router-link>
                <button class="dropdown-item dropdown-item--danger" @click="handleLogout">
                  <span class="material-symbols-outlined">logout</span> 退出登录
                </button>
              </div>
            </div>
          </Teleport>
        </div>
      </div>
    </div>
  </header>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const showMenu = ref(false)

onMounted(() => {
  if (userStore.isLoggedIn) {
    userStore.fetchUserInfo()
  }
})

function handleClickOutside(e) {
  if (showMenu.value && !e.target.closest('.user-avatar')) {
    showMenu.value = false
  }
}

onMounted(() => document.addEventListener('click', handleClickOutside))
onUnmounted(() => document.removeEventListener('click', handleClickOutside))

function handleLogout() {
  userStore.clearAuth()
  showMenu.value = false
  router.push('/login')
}
</script>

<style scoped>
.nav-header {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 100;
  background: #FFFFFF;
  border-bottom: 1px solid var(--border);
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}

.nav-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
}

.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
  color: var(--primary);
  font-weight: 700;
  font-size: 24px;
}

.logo-text { color: var(--primary); font-weight: 700; }
.nav-links { display: flex; gap: 24px; }
.nav-link {
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 16px;
  font-weight: 500;
  transition: color 0.2s;
  padding-bottom: 4px;
  border-bottom: 2px solid transparent;
}

.nav-link:hover { color: var(--primary); }
.nav-link.active { color: var(--primary); font-weight: 600; border-bottom-color: var(--primary); }
.member-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  background: linear-gradient(135deg, #d4a574, #c4944a);
  color: #fff;
  cursor: default;
}
.user-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 500;
  background: var(--bg-base);
  color: var(--text-muted);
  border: 1px solid var(--border);
  cursor: default;
}
.nav-actions { display: flex; align-items: center; gap: 16px; }
.icon-btn {
  background: none;
  border: none;
  color: var(--text-secondary);
  cursor: pointer;
  padding: 8px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.icon-btn:hover { color: var(--primary); background: var(--bg-hover); }
.user-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 16px;
  color: var(--on-primary);
  cursor: pointer;
  border: 2px solid var(--primary-fixed);
  position: relative;
}
.user-avatar:hover { border-color: var(--primary); }
.user-dropdown {
  position: absolute;
  top: 56px;
  right: 0;
  width: 240px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: var(--shadow-hover);
}
.dropdown-header { padding: 16px; border-bottom: 1px solid var(--border); }
.dropdown-name { display: block; font-weight: 600; font-size: 14px; color: var(--text-primary); }
.dropdown-email { display: block; font-size: 12px; color: var(--text-secondary); margin-top: 2px; }
.dropdown-badge-member {
  display: inline-block;
  margin-top: 6px;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 700;
  background: linear-gradient(135deg, #d4a574, #c4944a);
  color: #fff;
}
.dropdown-menu { padding: 8px; }
.dropdown-item {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 10px 12px;
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 14px;
  cursor: pointer;
  border-radius: 8px;
  text-decoration: none;
}
.dropdown-item:hover { background: var(--bg-hover); color: var(--primary); }
.dropdown-item--danger:hover { background: var(--danger-light); color: var(--danger); }
.dropdown-item .material-symbols-outlined { font-size: 20px; }

@media (max-width: 768px) {
  .nav-inner { padding: 12px 16px; }
  .nav-links { display: none; }
}
</style>
