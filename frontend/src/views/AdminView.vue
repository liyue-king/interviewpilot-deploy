<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getAdminUsers, toggleMember, toggleAdmin } from '@/api'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'

const router = useRouter()
const userStore = useUserStore()
const users = ref([])
const total = ref(0)
const page = ref(1)
const size = 20
const loading = ref(false)

function loadUsers() {
  loading.value = true
  getAdminUsers({ page: page.value, size })
    .then((res) => {
      if (res.code === 0 && res.data) {
        users.value = res.data.items || []
        total.value = res.data.total || 0
      }
    })
    .catch(() => ElMessage.error('加载用户列表失败'))
    .finally(() => { loading.value = false })
}

function handleToggleMember(user) {
  toggleMember(user.id)
    .then((res) => {
      if (res.code === 0) {
        user.is_member = res.data.is_member
        ElMessage.success(res.data.is_member ? '已设为会员' : '已取消会员')
      }
    })
    .catch(() => ElMessage.error('操作失败'))
}

function handleToggleAdmin(user) {
  if (user.id === userStore.user?.id) {
    ElMessage.warning('不能修改自己的管理员权限')
    return
  }
  toggleAdmin(user.id)
    .then((res) => {
      if (res.code === 0) {
        user.is_admin = res.data.is_admin
        ElMessage.success(res.data.is_admin ? '已设为管理员' : '已取消管理员')
      }
    })
    .catch(() => ElMessage.error('操作失败'))
}

onMounted(() => {
  if (!userStore.isAdmin) {
    router.replace('/dashboard')
    return
  }
  loadUsers()
})
</script>

<template>
  <div class="admin-page">
    <TopNav />
    <main class="admin-main">
      <header class="admin-header">
        <h1 class="admin-title">管理后台</h1>
        <p class="admin-subtitle">用户管理 &middot; 会员管理</p>
      </header>

      <section class="stats-row">
        <div class="stat-card">
          <span class="stat-num">{{ total }}</span>
          <span class="stat-label">总用户数</span>
        </div>
        <div class="stat-card">
          <span class="stat-num">{{ users.filter(u => u.is_member).length }}</span>
          <span class="stat-label">会员数</span>
        </div>
        <div class="stat-card">
          <span class="stat-num">{{ users.filter(u => u.is_admin).length }}</span>
          <span class="stat-label">管理员数</span>
        </div>
      </section>

      <section class="table-section">
        <el-table :data="users" v-loading="loading" stripe style="width:100%">
          <el-table-column prop="id" label="ID" width="70" />
          <el-table-column prop="username" label="用户名" width="140" />
          <el-table-column prop="email" label="邮箱" min-width="200" />
          <el-table-column label="会员" width="100" align="center">
            <template #default="{ row }">
              <el-switch
                :model-value="row.is_member"
                active-color="#d4a574"
                @change="handleToggleMember(row)"
              />
            </template>
          </el-table-column>
          <el-table-column label="管理员" width="100" align="center">
            <template #default="{ row }">
              <el-switch
                :model-value="row.is_admin"
                active-color="#4a7c59"
                :disabled="row.id === userStore.user?.id"
                @change="handleToggleAdmin(row)"
              />
            </template>
          </el-table-column>
          <el-table-column prop="interview_count" label="面试次数" width="100" align="center" />
          <el-table-column label="注册时间" width="170">
            <template #default="{ row }">
              {{ row.register_time?.slice(0, 10) || '-' }}
            </template>
          </el-table-column>
        </el-table>

        <div class="pagination-wrap" v-if="total > size">
          <el-pagination
            v-model:current-page="page"
            :page-size="size"
            :total="total"
            layout="prev, pager, next"
            @current-change="loadUsers"
          />
        </div>
      </section>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.admin-page {
  background: var(--bg-base);
  min-height: 100vh;
  padding-top: 72px;
}

.admin-main {
  max-width: 1100px;
  margin: 0 auto;
  padding: 32px 24px;
}

.admin-header {
  margin-bottom: 24px;
}

.admin-title {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 6px;
}

.admin-subtitle {
  font-size: 14px;
  color: var(--text-secondary);
}

.stats-row {
  display: flex;
  gap: 16px;
  margin-bottom: 28px;
}

.stat-card {
  flex: 1;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 20px;
  text-align: center;
}

.stat-num {
  display: block;
  font-size: 32px;
  font-weight: 700;
  color: var(--primary);
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.table-section {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px;
  box-shadow: var(--shadow-card);
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
</style>
