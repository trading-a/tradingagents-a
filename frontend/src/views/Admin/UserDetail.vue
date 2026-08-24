<template>
  <div class="admin-user-detail">
    <!-- 返回按钮 -->
    <div class="back-nav">
      <el-button :icon="ArrowLeft" @click="$router.push('/admin/users')">返回用户列表</el-button>
    </div>

    <el-row :gutter="20">
      <!-- 用户信息 -->
      <el-col :xs="24" :lg="10">
        <el-card v-loading="loading">
          <template #header>
            <span class="card-title">用户信息</span>
          </template>
          <el-descriptions :column="1" border v-if="user">
            <el-descriptions-item label="用户ID">{{ user._id }}</el-descriptions-item>
            <el-descriptions-item label="用户名">{{ user.username }}</el-descriptions-item>
            <el-descriptions-item label="邮箱">{{ user.email || '未设置' }}</el-descriptions-item>
            <el-descriptions-item label="余额">{{ user.balance_points ?? 0 }} 点</el-descriptions-item>
            <el-descriptions-item label="累计充值">{{ user.total_topup_points ?? 0 }} 点</el-descriptions-item>
            <el-descriptions-item label="累计消费">{{ user.total_consumed_points ?? 0 }} 点</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <!-- 余额操作 -->
      <el-col :xs="24" :lg="14">
        <el-card>
          <template #header>
            <span class="card-title">余额操作</span>
          </template>
          <div class="balance-actions">
            <el-button type="success" @click="openDialog('topup')">
              <el-icon><Plus /></el-icon>
              充值
            </el-button>
            <el-button type="warning" @click="openDialog('gift')">
              <el-icon><Present /></el-icon>
              赠送
            </el-button>
          </div>

          <!-- 最近交易 -->
          <div class="recent-transactions" style="margin-top: 24px">
            <h4>最近交易记录</h4>
            <el-table :data="recentTransactions" size="small" style="width: 100%" empty-text="暂无交易记录">
              <el-table-column prop="type" label="类型" width="80">
                <template #default="{ row }">
                  <el-tag :type="txTypeTag(row.type)" size="small">
                    {{ txTypeLabel(row.type) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="amount_points" label="点数" width="100" align="right">
                <template #default="{ row }">
                  <span :class="txAmountClass(row.amount_points)">
                    {{ txFormatAmount(row.amount_points) }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="balance_after" label="操作后余额" width="110" align="right">
                <template #default="{ row }">
                  {{ row.balance_after }} 点
                </template>
              </el-table-column>
              <el-table-column prop="reason" label="原因" min-width="180" show-overflow-tooltip>
                <template #default="{ row }">
                  {{ txFormatReason(row.reason) }}
                </template>
              </el-table-column>
              <el-table-column label="时间" width="160">
                <template #default="{ row }">
                  {{ formatDate(row.created_at) }}
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 操作对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogMode === 'topup' ? '用户充值' : '赠送点数'"
      width="420px"
      :close-on-click-modal="false"
    >
      <el-form :model="dialogForm" label-width="90px">
        <el-form-item label="用户名">
          <span class="user-name">{{ user?.username }}</span>
        </el-form-item>
        <el-form-item label="当前余额">
          <span>{{ user?.balance_points ?? 0 }} 点</span>
        </el-form-item>
        <el-form-item label="点数" required>
          <el-input-number
            v-model="dialogForm.points"
            :min="1"
            :max="999999"
            :step="100"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="原因">
          <el-input
            v-model="dialogForm.reason"
            type="textarea"
            :rows="2"
            placeholder="请输入操作原因"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button
          :type="dialogMode === 'topup' ? 'success' : 'warning'"
          @click="submitDialog"
          :loading="dialogLoading"
        >
          {{ dialogMode === 'topup' ? '确认充值' : '确认赠送' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Plus, Present } from '@element-plus/icons-vue'
import { adminApi, type AdminUserBalanceResponse, type AdminTransactionItem } from '@/api/admin'

const route = useRoute()
const userId = computed(() => route.params.id as string)

const loading = ref(false)
const user = ref<AdminUserBalanceResponse | null>(null)
const recentTransactions = ref<AdminTransactionItem[]>([])

// 对话框状态
const dialogVisible = ref(false)
const dialogMode = ref<'topup' | 'gift'>('topup')
const dialogLoading = ref(false)
const dialogForm = ref({ points: 100, reason: '' })

const openDialog = (mode: 'topup' | 'gift') => {
  dialogMode.value = mode
  dialogForm.value = { points: 100, reason: '' }
  dialogVisible.value = true
}

const submitDialog = async () => {
  if (!user.value) return
  if (dialogForm.value.points <= 0) {
    ElMessage.warning('点数必须大于0')
    return
  }
  try {
    dialogLoading.value = true
    const reason = dialogForm.value.reason || (dialogMode.value === 'topup' ? '管理员充值' : '管理员赠送')
    const apiCall = dialogMode.value === 'topup'
      ? adminApi.topup(userId.value, dialogForm.value.points, reason)
      : adminApi.gift(userId.value, dialogForm.value.points, reason)
    const res = await apiCall
    if (res.success) {
      ElMessage.success(res.message)
      dialogVisible.value = false
      loadUser()
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '操作失败')
  } finally {
    dialogLoading.value = false
  }
}

const loadUser = async () => {
  try {
    loading.value = true
    const res = await adminApi.getUserBalance(userId.value)
    if (res.success) {
      user.value = res.data
      recentTransactions.value = res.data.recent_transactions || []
    }
  } catch (error) {
    console.error('加载用户信息失败:', error)
  } finally {
    loading.value = false
  }
}

// 工具函数
const txTypeLabel = (type: string) => {
  const map: Record<string, string> = { recharge: '在线充值', topup: '系统充值', deduct: '消费', gift: '赠送', refund: '退款' }
  return map[type] || type
}
const txTypeTag = (type: string): 'success' | 'danger' | 'warning' | 'info' => {
  const map: Record<string, 'success' | 'danger' | 'warning' | 'info'> = { recharge: 'success', topup: 'success', deduct: 'danger', gift: 'warning', refund: 'info' }
  return map[type] || 'info'
}
// 点数变动按数值本身符号显示（库中 amount_points 已带符号，如消费为负数）
const txFormatAmount = (points: number) => (points >= 0 ? `+${points}` : `${points}`)
const txAmountClass = (points: number) => (points >= 0 ? 'amount-positive' : 'amount-negative')
// 原因中的英文渠道代码 → 中文名（历史数据兼容，展示层替换）
const TX_CHANNEL_NAME_MAP: Record<string, string> = {
  scan_pay: '扫码支付',
  wechat_native: '微信支付',
  alipay_page: '支付宝'
}
const txFormatReason = (reason: string): string => {
  if (!reason) return '-'
  return reason.replace(/\[([a-z_]+)\]/g, (match, code) => {
    const name = TX_CHANNEL_NAME_MAP[code]
    return name ? `[${name}]` : match
  })
}
const formatDate = (isoStr: string) => {
  try {
    return new Date(isoStr).toLocaleString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
  } catch {
    return isoStr
  }
}

onMounted(() => {
  loadUser()
})
</script>

<style scoped lang="scss">
.admin-user-detail {
  // max-width: 1000px;
}

.back-nav {
  margin-bottom: 16px;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
}

.balance-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.recent-transactions {
  h4 {
    margin: 0 0 12px;
    font-size: 14px;
    font-weight: 600;
    color: var(--el-text-color-secondary);
  }
}

.user-name {
  font-weight: 600;
}

.amount-positive {
  color: var(--el-color-success);
  font-weight: 600;
}

.amount-negative {
  color: var(--el-color-danger);
  font-weight: 600;
}
</style>
