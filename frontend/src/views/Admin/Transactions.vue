<template>
  <div class="admin-transactions">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">交易流水</span>
          <div class="header-actions">
            <el-select
              v-model="filterType"
              placeholder="全部类型"
              clearable
              style="width: 140px"
              @change="handleFilterChange"
            >
              <el-option label="全部" value="" />
              <el-option label="在线充值" value="recharge" />
              <el-option label="系统充值" value="topup" />
              <el-option label="消费" value="deduct" />
              <el-option label="赠送" value="gift" />
              <el-option label="退款" value="refund" />
            </el-select>
            <el-input
              v-model="filterUserId"
              placeholder="用户ID（可选）"
              clearable
              style="width: 240px"
              @change="handleFilterChange"
              @clear="handleFilterChange"
            />
            <el-button :icon="Refresh" @click="loadTransactions" :loading="loading">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table
        :data="transactions"
        v-loading="loading"
        stripe
        style="width: 100%"
        empty-text="暂无交易记录"
      >
        <el-table-column label="时间" width="170">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="用户" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.username">{{ row.username }} ({{ row.user_id }})</span>
            <span v-else>{{ row.user_id }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="type" label="类型" width="90">
          <template #default="{ row }">
            <el-tag :type="getTypeTag(row.type)" size="small">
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
        <el-table-column prop="operator" label="操作人" width="120" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.operator">{{ row.operator }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { adminApi, type AdminTransactionItem } from '@/api/admin'

const loading = ref(false)
const transactions = ref<AdminTransactionItem[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(50)
const filterType = ref('')
const filterUserId = ref('')

const loadTransactions = async () => {
  try {
    loading.value = true
    const params: { page: number; limit: number; user_id?: string; tx_type?: string } = {
      page: currentPage.value,
      limit: pageSize.value,
    }
    if (filterType.value) params.tx_type = filterType.value
    if (filterUserId.value.trim()) params.user_id = filterUserId.value.trim()
    const res = await adminApi.getTransactions(params)
    if (res.success) {
      transactions.value = res.data.items
      total.value = res.data.total
    }
  } catch (error) {
    console.error('加载交易流水失败:', error)
  } finally {
    loading.value = false
  }
}

const handleFilterChange = () => {
  currentPage.value = 1
  loadTransactions()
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

// 工具函数
const getTypeLabel = (type: string) => {
  const map: Record<string, string> = { recharge: '在线充值', topup: '系统充值', deduct: '消费', gift: '赠送', refund: '退款' }
  return map[type] || type
}
const getTypeTag = (type: string): 'success' | 'danger' | 'warning' | 'info' => {
  const map: Record<string, 'success' | 'danger' | 'warning' | 'info'> = { recharge: 'success', topup: 'success', deduct: 'danger', gift: 'warning', refund: 'info' }
  return map[type] || 'info'
}
// 点数变动按数值本身符号显示（库中 amount_points 已带符号，如消费为负数）
const formatAmount = (points: number) => (points >= 0 ? `+${points}` : `${points}`)
const getAmountClass = (points: number) => (points >= 0 ? 'amount-positive' : 'amount-negative')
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
const formatDateTime = (isoStr: string) => {
  try {
    return new Date(isoStr).toLocaleString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' })
  } catch {
    return isoStr
  }
}

onMounted(() => {
  loadTransactions()
})
</script>

<style scoped lang="scss">
.admin-transactions {
  // max-width: 1300px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;

  .title {
    font-size: 16px;
    font-weight: 600;
  }

  .header-actions {
    display: flex;
    gap: 10px;
    align-items: center;
    flex-wrap: wrap;
  }
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.amount-positive {
  color: var(--el-color-success);
  font-weight: 600;
}

.amount-negative {
  color: var(--el-color-danger);
  font-weight: 600;
}

.text-muted {
  color: var(--el-text-color-placeholder);
}
</style>
