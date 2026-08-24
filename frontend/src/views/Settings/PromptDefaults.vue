<!-- frontend/src/views/Settings/PromptDefaults.vue -->
<template>
  <div class="prompt-defaults">
    <div class="page-header">
      <h2 class="page-title">系统提示词管理</h2>
      <p class="page-desc">
        修改系统默认提示词将全局生效（对所有未自定义的用户），不会覆盖用户已自定义的提示词。保存时需保留必需占位符。
      </p>
    </div>

    <div v-loading="loading">
      <el-collapse v-model="activeGroups">
        <el-collapse-item v-for="group in grouped" :key="group.name" :name="group.name">
          <template #title>
            <span class="group-title">{{ group.name }}（{{ group.items.length }}）</span>
          </template>
          <div v-for="item in group.items" :key="item.agent_key" class="agent-block">
            <div class="agent-head">
              <span class="agent-name">
                {{ item.name }}
                <el-tag v-if="!item.enabled" type="info" size="small">未启用</el-tag>
              </span>
              <el-tag v-if="item.is_modified" type="warning" size="small">已修改</el-tag>
              <el-tag v-else type="info" size="small">代码默认</el-tag>
            </div>
            <el-input
              v-model="drafts[item.agent_key]"
              type="textarea"
              :rows="8"
              maxlength="20000"
              show-word-limit
              class="mb-8"
            />
            <div class="agent-actions">
              <el-button size="small" type="primary" :loading="savingKey === item.agent_key"
                         @click="save(item)">保存默认</el-button>
              <el-button size="small" :loading="resettingKey === item.agent_key"
                         @click="reset(item)">重置为代码默认</el-button>
            </div>
          </div>
        </el-collapse-item>
      </el-collapse>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { promptsApi } from '@/api/prompts'
import type { PromptDefaultItem } from '@/types/prompts'

const loading = ref(false)
const savingKey = ref('')
const resettingKey = ref('')
const items = ref<PromptDefaultItem[]>([])
const drafts = ref<Record<string, string>>({})
const activeGroups = ref(['分析师'])

const grouped = computed(() => {
  const order = ['分析师', '研究员', '决策', '风控']
  return order.map((name) => ({
    name,
    items: items.value.filter((i) => i.group === name),
  })).filter((g) => g.items.length > 0)
})

function fillDrafts() {
  items.value.forEach((i) => { drafts.value[i.agent_key] = i.current_default })
}

async function load() {
  loading.value = true
  try {
    const res = await promptsApi.getPromptDefaults()
    items.value = res.data.defaults
    fillDrafts()
  } catch { ElMessage.error('加载失败') } finally { loading.value = false }
}

async function save(item: PromptDefaultItem) {
  savingKey.value = item.agent_key
  try {
    const res = await promptsApi.savePromptDefault(item.agent_key, drafts.value[item.agent_key])
    ElMessage.success(res.message || '已保存')
    await load()
  } catch (e: any) {
    const d = e?.response?.data?.detail
    if (d && typeof d === 'object') {
      const parts: string[] = []
      if (d.missing?.length) parts.push(`缺少占位符：${d.missing.join(', ')}`)
      if (d.extra?.length) parts.push(`不支持的占位符：${d.extra.join(', ')}`)
      ElMessage.error(parts.join('；') || '校验失败')
    } else { ElMessage.error('保存失败') }
  } finally { savingKey.value = '' }
}

async function reset(item: PromptDefaultItem) {
  try {
    await ElMessageBox.confirm(`将 ${item.name} 的默认提示词重置为代码默认，是否继续？`, '重置确认', { type: 'warning' })
  } catch { return }
  resettingKey.value = item.agent_key
  try {
    await promptsApi.resetPromptDefault(item.agent_key)
    ElMessage.success('已重置')
    await load()
  } catch { ElMessage.error('重置失败') } finally { resettingKey.value = '' }
}

onMounted(load)
</script>

<style lang="scss" scoped>
.prompt-defaults { padding: 16px 24px; }
.page-title { margin: 0 0 8px; font-size: 20px; }
.page-desc { margin: 0 0 16px; color: var(--el-text-color-secondary); }
.group-title { font-weight: 600; }
.agent-block { padding: 12px 8px; border-bottom: 1px solid var(--el-border-color-lighter); }
.agent-head { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.agent-name { font-weight: 500; display: flex; align-items: center; gap: 8px; }
.mb-8 { margin-bottom: 8px; }
.agent-actions { display: flex; gap: 8px; }
</style>
