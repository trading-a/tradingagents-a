<template>
  <div class="admin-pricing">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">定价配置</span>
          <div class="header-actions">
            <el-button type="primary" :icon="Plus" @click="openCreateDialog">新增配置</el-button>
            <el-button :icon="Refresh" @click="loadPricing" :loading="loading">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table
        :data="pricingList"
        v-loading="loading"
        stripe
        style="width: 100%"
        empty-text="暂无定价配置"
      >
        <el-table-column prop="provider" label="提供商" min-width="100" />
        <el-table-column prop="model_name" label="模型名称" min-width="140" show-overflow-tooltip />
        <el-table-column prop="input_price_per_1k" label="输入价格 (每1k tokens)" width="170" align="right">
          <template #default="{ row }">
            {{ row.points_input_per_1k }} 点
          </template>
        </el-table-column>
        <el-table-column prop="output_price_per_1k" label="输出价格 (每1k tokens)" width="170" align="right">
          <template #default="{ row }">
            {{ row.points_output_per_1k }} 点
          </template>
        </el-table-column>
        <el-table-column prop="markup" label="上浮比例" width="100" align="center">
          <template #default="{ row }">
            {{ row.markup_ratio ? ((row.markup_ratio - 1) * 100).toFixed(0) + '%' : '默认(30%)' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="openEditDialog(row)">编辑</el-button>
            <el-popconfirm
              title="确定删除此定价配置？"
              confirm-button-text="删除"
              @confirm="doDelete(row)"
            >
              <template #reference>
                <el-button type="danger" size="small" link>删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEditing ? '编辑定价' : '新增定价'"
      width="500px"
      :close-on-click-modal="false"
      @close="resetForm"
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="formRules"
        label-width="140px"
      >
        <el-form-item label="提供商" prop="provider">
          <el-input v-model="form.provider" placeholder="例如: openai, deepseek" />
        </el-form-item>
        <el-form-item label="模型名称" prop="model_name">
          <el-input v-model="form.model_name" placeholder="例如: gpt-4o, deepseek-chat" />
        </el-form-item>
        <el-form-item label="输入成本 (RMB/1k tokens)" prop="cost_input_per_1k">
          <el-input-number
            v-model="form.cost_input_per_1k"
            :min="0"
            :precision="4"
            :step="0.001"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="输出成本 (RMB/1k tokens)" prop="cost_output_per_1k">
          <el-input-number
            v-model="form.cost_output_per_1k"
            :min="0"
            :precision="4"
            :step="0.001"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="溢价系数" prop="markup_ratio">
          <el-input-number
            v-model="form.markup_ratio"
            :min="1.0"
            :max="10.0"
            :precision="2"
            :step="0.1"
            controls-position="right"
            style="width: 100%"
          />
          <span class="form-hint">售价 = 成本 × 溢价系数 × 100（转为点数）。默认 1.30 表示 30% 加成。</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="dialogLoading">
          {{ isEditing ? '保存修改' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { adminApi, type AdminPricingItem } from '@/api/admin'

const loading = ref(false)
const pricingList = ref<AdminPricingItem[]>([])

// 表单
const dialogVisible = ref(false)
const dialogLoading = ref(false)
const isEditing = ref(false)
const editingId = ref<string | null>(null)
const formRef = ref<FormInstance>()
const form = ref<AdminPricingItem>({
  provider: '',
  model_name: '',
  cost_input_per_1k: 0,
  cost_output_per_1k: 0,
  points_input_per_1k: 0,
  points_output_per_1k: 0,
  markup_ratio: 1.3,
})

const formRules: FormRules = {
  provider: [{ required: true, message: '请输入提供商名称', trigger: 'blur' }],
  model_name: [{ required: true, message: '请输入模型名称', trigger: 'blur' }],
  cost_input_per_1k: [{ required: true, message: '请输入输入成本', trigger: 'blur' }],
  cost_output_per_1k: [{ required: true, message: '请输入输出成本', trigger: 'blur' }],
}

const resetForm = () => {
  form.value = { provider: '', model_name: '', cost_input_per_1k: 0, cost_output_per_1k: 0, points_input_per_1k: 0, points_output_per_1k: 0, markup_ratio: 1.3 }
  isEditing.value = false
  editingId.value = null
  formRef.value?.resetFields()
}

const openCreateDialog = () => {
  resetForm()
  dialogVisible.value = true
}

const openEditDialog = (row: AdminPricingItem) => {
  isEditing.value = true
  editingId.value = row._id || null
  form.value = {
    provider: row.provider,
    model_name: row.model_name,
    cost_input_per_1k: row.cost_input_per_1k,
    cost_output_per_1k: row.cost_output_per_1k,
    points_input_per_1k: row.points_input_per_1k,
    points_output_per_1k: row.points_output_per_1k,
    markup_ratio: row.markup_ratio || 1.3,
  }
  dialogVisible.value = true
}

const submitForm = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  try {
    dialogLoading.value = true
    const payload = { ...form.value }
    let res
    if (isEditing.value && editingId.value) {
      res = await adminApi.updatePricing(editingId.value, payload)
    } else {
      res = await adminApi.savePricing(payload)
    }
    if (res.success) {
      ElMessage.success(res.message)
      dialogVisible.value = false
      loadPricing()
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '操作失败')
  } finally {
    dialogLoading.value = false
  }
}

const doDelete = async (row: AdminPricingItem) => {
  if (!row._id) return
  try {
    const res = await adminApi.deletePricing(row._id)
    if (res.success) {
      ElMessage.success('已删除')
      loadPricing()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '删除失败')
  }
}

const loadPricing = async () => {
  try {
    loading.value = true
    const res = await adminApi.getPricing()
    if (res.success) {
      pricingList.value = res.data
    }
  } catch (error) {
    console.error('加载定价配置失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadPricing()
})
</script>

<style scoped lang="scss">
.admin-pricing {
  // max-width: 1100px;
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
  }
}

.form-hint {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
  display: block;
}
</style>
