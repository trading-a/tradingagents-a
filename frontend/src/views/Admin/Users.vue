<template>
  <div class="admin-users">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">用户管理</span>
          <div class="header-actions">
            <el-input
              v-model="searchQuery"
              placeholder="搜索用户名或邮箱"
              :prefix-icon="Search"
              clearable
              style="width: 260px"
              @input="handleSearch"
            />
            <el-button :icon="Refresh" @click="loadUsers" :loading="loading">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table
        :data="filteredUsers"
        v-loading="loading"
        stripe
        style="width: 100%"
        @row-click="goToDetail"
      >
        <el-table-column prop="_id" label="用户ID" width="100" show-overflow-tooltip />
        <el-table-column prop="username" label="用户名" min-width="120" show-overflow-tooltip />
        <el-table-column prop="email" label="邮箱" min-width="120" show-overflow-tooltip />
        <el-table-column prop="balance_points" label="余额" width="80" align="right">
          <template #default="{ row }">
            {{ row.balance_points }} 点
          </template>
        </el-table-column>
        <el-table-column prop="total_analyses" label="分析次数" width="90" align="right" />
        <el-table-column prop="is_admin" label="管理员" width="80" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.is_admin" type="danger" size="small">是</el-tag>
            <span v-else class="text-muted">否</span>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
              {{ row.is_active ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_analysis_time" label="最后报告时间" width="160">
          <template #default="{ row }">
            {{ row.last_analysis_time ? new Date(row.last_analysis_time).toLocaleString('zh-CN') : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="last_login_time" label="最后登录时间" width="160">
          <template #default="{ row }">
            {{ row.last_login_time ? new Date(row.last_login_time).toLocaleString('zh-CN') : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="last_login_ip" label="登录IP" width="140" />
        <el-table-column prop="last_login_ip_region" label="IP归属地" width="130" />
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click.stop="goToDetail(row)">
              详情
            </el-button>
            <el-button type="success" size="small" link @click.stop="openTopupDialog(row)">
              充值
            </el-button>
            <el-button type="warning" size="small" link @click.stop="openGiftDialog(row)">
              赠送
            </el-button>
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

    <!-- 充值/赠送对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogMode === 'topup' ? '用户充值' : '赠送点数'"
      width="420px"
      :close-on-click-modal="false"
    >
      <el-form :model="dialogForm" label-width="90px">
        <el-form-item label="用户">
          <span class="user-name">{{ selectedUser?.username }}</span>
        </el-form-item>
        <el-form-item label="当前余额">
          <span>{{ selectedUser?.balance_points ?? 0 }} 点</span>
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
            :placeholder="dialogMode === 'topup' ? '管理员充值' : '管理员赠送'"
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
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search, Refresh } from '@element-plus/icons-vue'
import { adminApi, type AdminUserItem } from '@/api/admin'

const router = useRouter()

const loading = ref(false)
const users = ref<AdminUserItem[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(50)
const searchQuery = ref('')

// 搜索过滤（前端筛选，因为后端暂未提供搜索参数）
const filteredUsers = computed(() => {
  if (!searchQuery.value.trim()) return users.value
  const q = searchQuery.value.trim().toLowerCase()
  return users.value.filter(
    (u) => u.username?.toLowerCase().includes(q) || u.email?.toLowerCase().includes(q)
  )
})

// 充值/赠送对话框
const dialogVisible = ref(false)
const dialogMode = ref<'topup' | 'gift'>('topup')
const dialogLoading = ref(false)
const selectedUser = ref<AdminUserItem | null>(null)
const dialogForm = ref({ points: 100, reason: '' })

const goToDetail = (row: AdminUserItem) => {
  router.push(`/admin/users/${row._id}`)
}

const openTopupDialog = (row: AdminUserItem) => {
  selectedUser.value = row
  dialogMode.value = 'topup'
  dialogForm.value = { points: 100, reason: '' }
  dialogVisible.value = true
}

const openGiftDialog = (row: AdminUserItem) => {
  selectedUser.value = row
  dialogMode.value = 'gift'
  dialogForm.value = { points: 100, reason: '' }
  dialogVisible.value = true
}

const submitDialog = async () => {
  if (!selectedUser.value) return
  if (dialogForm.value.points <= 0) {
    ElMessage.warning('点数必须大于0')
    return
  }
  try {
    dialogLoading.value = true
    const reason = dialogForm.value.reason || (dialogMode.value === 'topup' ? '管理员充值' : '管理员赠送')
    const apiCall = dialogMode.value === 'topup'
      ? adminApi.topup(selectedUser.value._id, dialogForm.value.points, reason)
      : adminApi.gift(selectedUser.value._id, dialogForm.value.points, reason)
    const res = await apiCall
    if (res.success) {
      ElMessage.success(res.message)
      dialogVisible.value = false
      loadUsers()
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '操作失败')
  } finally {
    dialogLoading.value = false
  }
}

const loadUsers = async () => {
  try {
    loading.value = true
    const skip = (currentPage.value - 1) * pageSize.value
    const res = await adminApi.getUsers(skip, pageSize.value)
    if (res.success) {
      users.value = res.data.users
      total.value = res.data.total
    }
  } catch (error) {
    console.error('加载用户列表失败:', error)
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  // 前端筛选，无需重新请求
}

const handlePageChange = (page: number) => {
  currentPage.value = page
  loadUsers()
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  loadUsers()
}

onMounted(() => {
  loadUsers()
})
</script>

<style scoped lang="scss">
.admin-users {
  // max-width: 1200px;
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
  }
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.text-muted {
  color: var(--el-text-color-placeholder);
}

.user-name {
  font-weight: 600;
}
</style>
