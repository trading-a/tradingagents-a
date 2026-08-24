<template>
  <div class="admin-recharge-packages">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">充值套餐管理</span>
          <div class="header-actions">
            <el-button type="primary" :icon="Plus" @click="openCreateDialog">新增套餐</el-button>
            <el-button :icon="Refresh" @click="loadPackages" :loading="loading">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table :data="packages" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="name" label="套餐名称" width="140" />
        <el-table-column label="金额" width="120" align="right">
          <template #default="{ row }">¥{{ (row.amount_fen / 100).toFixed(2) }}</template>
        </el-table-column>
        <el-table-column label="积分" width="100" align="right">
          <template #default="{ row }">{{ row.points + row.bonus_points }}</template>
        </el-table-column>
        <el-table-column label="赠送" width="80" align="right">
          <template #default="{ row }">{{ row.bonus_points || '-' }}</template>
        </el-table-column>
        <el-table-column prop="tag" label="角标" width="100" />
        <el-table-column prop="sort_order" label="排序" width="80" align="center" />
        <el-table-column label="启用" width="80" align="center">
          <template #default="{ row }">
            <el-switch v-model="row.is_enabled" size="small" @change="(v: any) => handleToggle(row, !!v)" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="openEditDialog(row)">编辑</el-button>
            <el-popconfirm title="确定删除？" @confirm="doDelete(row._id)">
              <template #reference>
                <el-button type="danger" size="small" link>删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEditing ? '编辑套餐' : '新增套餐'" width="460px" :close-on-click-modal="false">
      <el-form ref="formRef" :model="form" :rules="formRules" label-width="100px">
        <el-form-item label="套餐名称" prop="name">
          <el-input v-model="form.name" placeholder="如: 入门套餐" />
        </el-form-item>
        <el-form-item label="金额(元)" prop="amount_yuan">
          <el-input-number v-model="form.amount_yuan" :min="0.01" :precision="2" :step="1" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="积分数" prop="points">
          <el-input-number v-model="form.points" :min="1" :step="10" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="赠送积分">
          <el-input-number v-model="form.bonus_points" :min="0" :step="10" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="角标文案">
          <el-input v-model="form.tag" placeholder="如: 最划算（可空）" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sort_order" :min="0" :step="1" controls-position="right" style="width: 100%" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="form.is_enabled" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="dialogLoading">{{ isEditing ? '保存' : '创建' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { adminGetPackages, adminCreatePackage, adminUpdatePackage, adminDeletePackage, type AdminRechargePackage } from '@/api/payment'

const loading = ref(false)
const packages = ref<AdminRechargePackage[]>([])

const dialogVisible = ref(false)
const dialogLoading = ref(false)
const isEditing = ref(false)
const editingId = ref<string | null>(null)
const formRef = ref<FormInstance>()
const form = ref({
  name: '',
  amount_yuan: 10,
  points: 100,
  bonus_points: 0,
  tag: '',
  sort_order: 1,
  is_enabled: true,
})

const formRules: FormRules = {
  name: [{ required: true, message: '请输入套餐名称', trigger: 'blur' }],
  amount_yuan: [{ required: true, message: '请输入金额', trigger: 'blur' }],
  points: [{ required: true, message: '请输入积分数', trigger: 'blur' }],
}

async function loadPackages() {
  loading.value = true
  try {
    const res = await adminGetPackages()
    if (res.success) packages.value = res.data
  } catch (e) { console.error(e) }
  finally { loading.value = false }
}

function openCreateDialog() {
  isEditing.value = false
  editingId.value = null
  form.value = { name: '', amount_yuan: 10, points: 100, bonus_points: 0, tag: '', sort_order: 1, is_enabled: true }
  dialogVisible.value = true
}

function openEditDialog(row: AdminRechargePackage) {
  isEditing.value = true
  editingId.value = row._id || null
  form.value = {
    name: row.name,
    amount_yuan: row.amount_fen / 100,
    points: row.points,
    bonus_points: row.bonus_points || 0,
    tag: row.tag || '',
    sort_order: row.sort_order || 1,
    is_enabled: row.is_enabled,
  }
  dialogVisible.value = true
}

async function submitForm() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  dialogLoading.value = true
  try {
    const data: AdminRechargePackage = {
      name: form.value.name,
      amount_fen: Math.round(form.value.amount_yuan * 100),
      points: form.value.points,
      bonus_points: form.value.bonus_points,
      tag: form.value.tag,
      sort_order: form.value.sort_order,
      is_enabled: form.value.is_enabled,
    }
    let res
    if (isEditing.value && editingId.value) {
      res = await adminUpdatePackage(editingId.value, data)
    } else {
      res = await adminCreatePackage(data)
    }
    if (res.success) {
      ElMessage.success(isEditing.value ? '已更新' : '已创建')
      dialogVisible.value = false
      loadPackages()
    }
  } catch (e: any) {
    ElMessage.error(e?.message || '操作失败')
  } finally {
    dialogLoading.value = false
  }
}

async function doDelete(id?: string) {
  if (!id) return
  try {
    const res = await adminDeletePackage(id)
    if (res.success) {
      ElMessage.success('已删除')
      loadPackages()
    }
  } catch (e: any) {
    ElMessage.error(e?.message || '删除失败')
  }
}

async function handleToggle(row: AdminRechargePackage, v: boolean) {
  try {
    await adminUpdatePackage(row._id!, { ...row, is_enabled: v })
    ElMessage.success(v ? '已启用' : '已禁用')
  } catch (e: any) {
    row.is_enabled = !v
    ElMessage.error(e?.message || '操作失败')
  }
}

onMounted(() => loadPackages())
</script>

<style scoped lang="scss">
.card-header { display: flex; justify-content: space-between; align-items: center; .title { font-size: 16px; font-weight: 600; } .header-actions { display: flex; gap: 10px; } }
</style>
