<template>
  <div class="transaction-history-container">
    <el-card class="header-card" :body-style="{ 'display': 'none' }">
      <template #header>
        <div class="card-header">
          <span class="title"><el-icon>
              <Coin />
            </el-icon> 账户余额</span>
          <el-statistic title="" :value="balancePoints">
            <template #suffix>
              <span class="points-suffix">点</span>
            </template>
            <template #prefix>
              <el-icon>
                <Coin />
              </el-icon>
            </template>
          </el-statistic>
          <div class="header-actions">
            <el-button type="primary" :icon="Coin" @click="$router.push('/billing/recharge')">充值</el-button>
          </div>
        </div>
      </template>
    </el-card>

    <el-card class="header-card" style="margin-top: 20px">
      <template #header>
        <div class="card-header">
          <span class="title">
            <el-icon>
              <Coin />
            </el-icon>
            消费记录
          </span>
          <div class="header-actions">
            <el-select v-model="filterType" placeholder="交易类型" clearable @change="handleFilterChange"
              style="width: 140px; margin-right: 10px">
              <el-option label="全部" value="" />
              <el-option label="在线充值" value="recharge" />
              <el-option label="系统充值" value="topup" />
              <el-option label="消费" value="deduct" />
              <el-option label="赠送" value="gift" />
              <el-option label="退款" value="refund" />
            </el-select>
            <el-button type="primary" :icon="Refresh" @click="loadTransactions">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table :data="filteredTransactions" v-loading="loading" stripe style="width: 100%" empty-text="暂无消费记录">
        <el-table-column prop="created_at" label="时间" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="type" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getTypeTagType(row.type)" size="small">
              {{ getTypeLabel(row.type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="amount_points" label="点数变动" width="120" align="right">
          <template #default="{ row }">
            <span :class="getAmountClass(row.amount_points)">
              {{ formatAmount(row.amount_points) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="balance_after" label="操作后余额" width="120" align="right">
          <template #default="{ row }">
            {{ row.balance_after }} 点
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="原因" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            {{ formatReason(row.reason) }}
          </template>
        </el-table-column>
        <el-table-column prop="analysis_id" label="关联分析" width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.analysis_id">{{ row.analysis_id }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination v-model:current-page="currentPage" v-model:page-size="pageSize" :total="total"
          :page-sizes="[10, 20, 50]" layout="total, sizes, prev, pager, next, jumper" @size-change="handleSizeChange"
          @current-change="handlePageChange" />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Coin, Refresh } from '@element-plus/icons-vue'
import { getBalance, getTransactions } from '@/api/billing'
import type { TransactionItem } from '@/api/billing'

const loading = ref(false)
const balancePoints = ref(0)
const transactions = ref<TransactionItem[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const filterType = ref('')

// 按类型在前端筛选（后端暂未提供类型筛选参数，后续可扩展）
const filteredTransactions = computed(() => {
  if (!filterType.value) return transactions.value
  return transactions.value.filter((item) => item.type === filterType.value)
})

const getTypeLabel = (type: string): string => {
  const map: Record<string, string> = {
    recharge: '在线充值',
    topup: '系统充值',
    deduct: '消费',
    gift: '赠送',
    refund: '退款'
  }
  return map[type] || type
}

const getTypeTagType = (type: string): 'success' | 'danger' | 'warning' | 'info' => {
  const map: Record<string, 'success' | 'danger' | 'warning' | 'info'> = {
    recharge: 'success',
    topup: 'success',
    deduct: 'danger',
    gift: 'warning',
    refund: 'info'
  }
  return map[type] || 'info'
}

// 点数变动按数值本身符号显示（库中 amount_points 已带符号，如消费为负数）
const formatAmount = (points: number): string => {
  return points >= 0 ? `+${points}` : `${points}`
}

const getAmountClass = (points: number): string => {
  return points >= 0 ? 'amount-positive' : 'amount-negative'
}

// 原因中的英文渠道代码 → 中文名（历史数据兼容，展示层替换）
const CHANNEL_NAME_MAP: Record<string, string> = {
  scan_pay: '扫码支付',
  wechat_native: '微信支付',
  alipay_page: '支付宝'
}

const formatReason = (reason: string): string => {
  if (!reason) return '-'
  return reason.replace(/\[([a-z_]+)\]/g, (match, code) => {
    const name = CHANNEL_NAME_MAP[code]
    return name ? `[${name}]` : match
  })
}

const formatDateTime = (isoStr: string): string => {
  try {
    const d = new Date(isoStr)
    return d.toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    })
  } catch {
    return isoStr
  }
}

const loadBalance = async () => {
  try {
    const res = await getBalance()
    if (res.success) {
      balancePoints.value = res.data.balance_points
    }
  } catch (error) {
    console.error('加载余额失败:', error)
  }
}

const loadTransactions = async () => {
  try {
    loading.value = true
    // 当有类型筛选时，加载更多数据以保证分页体验
    const limit = filterType.value ? Math.max(pageSize.value * 3, 60) : pageSize.value
    const res = await getTransactions(currentPage.value, limit)
    if (res.success) {
      transactions.value = res.data.items
      total.value = res.data.total
    }
  } catch (error) {
    console.error('加载消费记录失败:', error)
    ElMessage.error('加载消费记录失败')
  } finally {
    loading.value = false
  }
}

const handlePageChange = (page: number) => {
  currentPage.value = page
  loadTransactions()
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  loadTransactions()
}

const handleFilterChange = () => {
  currentPage.value = 1
  loadTransactions()
}

onMounted(() => {
  loadBalance()
  loadTransactions()
})
</script>

<style scoped lang="scss">
.transaction-history-container {
  padding: 20px;
}

.header-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;

    .title {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 16px;
      font-weight: 600;
    }

    .header-actions {
      display: flex;
      align-items: center;
    }
  }
}

.balance-overview {
  padding: 10px 0;

  .points-suffix {
    font-size: 14px;
    color: #909399;
    margin-left: 4px;
  }
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.amount-positive {
  color: #67c23a;
  font-weight: 600;
}

.amount-negative {
  color: #f56c6c;
  font-weight: 600;
}

.text-muted {
  color: #c0c4cc;
}
</style>
