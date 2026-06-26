<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { continuePayment, getPaymentHistory, queryPaymentStatus } from '@/api'
import { ElMessage } from 'element-plus'
import TopNav from '@/components/layout/TopNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { Refresh } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const orders = ref([])
const loading = ref(false)
const checkingMap = ref({})

const statusConfig = {
  WAIT_BUYER_PAY: { label: '待支付', type: 'warning' },
  TRADE_SUCCESS: { label: '已支付', type: 'success' },
  TRADE_CLOSED: { label: '已过期', type: 'info' },
}

function getStatus(order) {
  return statusConfig[order.status] || { label: order.status, type: 'info' }
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

function formatAmount(amount) {
  return amount != null ? `¥${Number(amount).toFixed(2)}` : '-'
}

async function loadOrders() {
  loading.value = true
  try {
    const res = await getPaymentHistory()
    orders.value = res.data?.items || []
  } catch {
    orders.value = []
  } finally {
    loading.value = false
  }
}

async function refreshStatus(orderNo) {
  checkingMap.value[orderNo] = true
  try {
    const res = await queryPaymentStatus(orderNo)
    if (res.code === 0 && res.data) {
      const order = orders.value.find(o => o.order_no === orderNo)
      if (order) order.status = res.data.status
      if (res.data.status === 'TRADE_SUCCESS') {
        ElMessage.success('支付成功！')
      } else {
        ElMessage.info('尚未支付，请完成支付')
      }
    }
  } catch {
    ElMessage.error('同步失败')
  } finally {
    checkingMap.value[orderNo] = false
  }
}

async function continuePay(orderNo) {
  checkingMap.value[orderNo] = true
  try {
    const res = await continuePayment(orderNo)
    if (res.code === 0 && res.data?.pay_url) {
      window.open(res.data.pay_url, '_blank')
      ElMessage.success('已打开支付页面')
    } else {
      ElMessage.error(res.message || '操作失败')
    }
  } catch {
    ElMessage.error('网络异常')
  } finally {
    checkingMap.value[orderNo] = false
  }
}

onMounted(async () => {
  await loadOrders()
  // 从支付宝支付页跳回时，自动同步所有待支付订单状态
  const pendingOrders = orders.value.filter(o => o.status === 'WAIT_BUYER_PAY')
  for (const o of pendingOrders) {
    await refreshStatus(o.order_no)
  }
})
</script>

<template>
  <div class="orders-page">
    <TopNav />
    <main class="orders-main">
      <header class="page-head">
        <div>
          <div class="eyebrow">支付管理</div>
          <h1>我的订单</h1>
          <p>查看和管理支付订单，支付完成后点击刷新同步状态。</p>
        </div>
        <div class="head-actions">
          <el-button :icon="Refresh" @click="loadOrders" :loading="loading">刷新列表</el-button>
          <el-button type="primary" @click="router.push('/pricing')">购买套餐</el-button>
        </div>
      </header>

      <section class="table-card">
        <el-table :data="orders" :loading="loading" style="width:100%" empty-text="暂无订单记录">
          <el-table-column label="订单号" min-width="240">
            <template #default="{ row }">
              <span class="order-no">{{ row.order_no }}</span>
            </template>
          </el-table-column>
          <el-table-column label="套餐" min-width="160">
            <template #default="{ row }">
              <span class="subject">{{ row.subject }}</span>
            </template>
          </el-table-column>
          <el-table-column label="金额" min-width="100">
            <template #default="{ row }">
              <span class="amount">{{ formatAmount(row.amount) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" min-width="110">
            <template #default="{ row }">
              <el-tag :type="getStatus(row).type" size="small" round>{{ getStatus(row).label }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="支付时间" min-width="180">
            <template #default="{ row }">
              <span class="time">{{ formatDate(row.paid_at) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="创建时间" min-width="180">
            <template #default="{ row }">
              <span class="time">{{ formatDate(row.create_time) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" min-width="180" align="right">
            <template #default="{ row }">
              <template v-if="row.status === 'WAIT_BUYER_PAY'">
                <el-button
                  size="small"
                  type="primary"
                  :loading="checkingMap[row.order_no]"
                  @click="continuePay(row.order_no)"
                >
                  继续支付
                </el-button>
                <el-button
                  size="small"
                  plain
                  :loading="checkingMap[row.order_no]"
                  @click="refreshStatus(row.order_no)"
                >
                  刷新状态
                </el-button>
              </template>
            </template>
          </el-table-column>
        </el-table>
      </section>

      <footer class="pager-row">
        <span>共 {{ orders.length }} 条订单</span>
      </footer>
    </main>
    <SiteFooter />
  </div>
</template>

<style scoped>
.orders-page {
  min-height: 100vh;
  background: var(--bg-base);
  padding-top: 72px;
}
.orders-main {
  max-width: 1200px;
  margin: 0 auto;
  padding: 24px;
}
.page-head {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  align-items: flex-end;
  margin-bottom: 18px;
  flex-wrap: wrap;
}
.eyebrow {
  color: var(--primary);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: .12em;
  font-weight: 700;
}
.page-head h1 {
  font-size: 32px;
  color: var(--text-primary);
  margin-top: 8px;
}
.page-head p {
  color: var(--text-secondary);
  margin-top: 8px;
}
.head-actions {
  display: flex;
  gap: 12px;
}
.table-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: var(--shadow-card);
  padding: 6px 0;
  overflow: hidden;
}
.order-no {
  font-family: 'SF Mono', 'Fira Code', monospace;
  font-size: 13px;
  color: var(--text-secondary);
}
.subject {
  font-weight: 600;
  color: var(--text-primary);
}
.amount {
  font-weight: 700;
  color: var(--primary);
}
.time {
  font-size: 13px;
  color: var(--text-secondary);
}
.pager-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-top: 16px;
  color: var(--text-secondary);
}
</style>
