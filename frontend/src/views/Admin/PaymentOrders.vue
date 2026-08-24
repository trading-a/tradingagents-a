<template>
  <div class="admin-payment-orders">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">支付订单</span>
          <el-button :icon="Refresh" @click="loadOrders" :loading="loading">刷新</el-button>
        </div>
      </template>

      <!-- 筛选 -->
      <el-form :inline="true" class="filter-form">
        <el-form-item label="用户ID">
          <el-input v-model="filters.user_id" placeholder="可选" clearable size="small" style="width: 200px" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部" clearable size="small" style="width: 120px">
            <el-option label="待支付" value="pending" />
            <el-option label="已支付" value="paid" />
            <el-option label="已过期" value="expired" />
            <el-option label="已关闭" value="closed" />
          </el-select>
        </el-form-item>
        <el-form-item label="渠道">
          <el-select v-model="filters.channel_key" placeholder="全部" clearable size="small" style="width: 140px">
            <el-option label="微信支付" value="wechat_native" />
            <el-option label="支付宝" value="alipay_page" />
            <el-option label="扫码支付" value="scan_pay" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="small" @click="loadOrders">查询</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="orders" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="order_no" label="订单号" min-width="220" show-overflow-tooltip />
        <el-table-column label="用户" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.username">{{ row.username }} ({{ row.user_id }})</span>
            <span v-else>{{ row.user_id }}</span>
          </template>
        </el-table-column>
        <el-table-column label="渠道" width="100">
          <template #default="{ row }">{{ channelLabel(row.channel_key) }}</template>
        </el-table-column>
        <el-table-column label="金额" width="100" align="right">
          <template #default="{ row }">¥{{ (row.amount_fen / 100).toFixed(2) }}</template>
        </el-table-column>
        <el-table-column label="积分" width="80" align="right">
          <template #default="{ row }">{{ row.points + (row.bonus_points || 0) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="到账" width="70" align="center">
          <template #default="{ row }">
            <el-tag :type="row.credited ? 'success' : 'info'" size="small">{{ row.credited ? '是' : '否' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170">
          <template #default="{ row }">{{ row.created_at ? new Date(row.created_at).toLocaleString() : '' }}</template>
        </el-table-column>
        <el-table-column label="支付时间" width="170">
          <template #default="{ row }">{{ row.paid_at ? new Date(row.paid_at).toLocaleString() : '-' }}</template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="page"
        v-model:page-size="limit"
        :total="total"
        :page-sizes="[20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @change="loadOrders"
        style="margin-top: 16px; justify-content: flex-end;"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { adminGetOrders, type PaymentOrderItem } from '@/api/payment'

const loading = ref(false)
const orders = ref<PaymentOrderItem[]>([])
const page = ref(1)
const limit = ref(50)
const total = ref(0)
const filters = reactive({ user_id: '', status: '', channel_key: '' })

type TagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

const statusType = (s: string): TagType => {
  const m: Record<string, TagType> = { pending: 'warning', paid: 'success', expired: 'info', closed: 'danger' }
  return m[s] || 'info'
}
const statusLabel = (s: string) => {
  const m: Record<string, string> = { pending: '待支付', paid: '已支付', expired: '已过期', closed: '已关闭' }
  return m[s] || s
}

// 渠道 key → 中文名
const channelLabel = (key: string) => {
  const m: Record<string, string> = { wechat_native: '微信支付', alipay_page: '支付宝', scan_pay: '扫码支付' }
  return m[key] || key
}

async function loadOrders() {
  loading.value = true
  try {
    const res = await adminGetOrders({
      page: page.value, limit: limit.value,
      user_id: filters.user_id || undefined,
      status: filters.status || undefined,
      channel_key: filters.channel_key || undefined,
    })
    if (res.success) {
      orders.value = res.data.items
      total.value = res.data.total
    }
  } catch (e) { console.error(e) }
  finally { loading.value = false }
}

onMounted(() => loadOrders())
</script>

<style scoped lang="scss">
.card-header { display: flex; justify-content: space-between; align-items: center; .title { font-size: 16px; font-weight: 600; } }
.filter-form { margin-bottom: 16px; }
</style>
