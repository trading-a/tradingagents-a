<!-- frontend/src/views/Settings/PromptEdit.vue -->
<template>
  <div class="prompt-edit">
    <div class="page-header">
      <el-button link @click="$router.push('/settings/prompts')">
        <el-icon><Back /></el-icon> 返回列表
      </el-button>
      <h2 class="page-title">{{ meta?.name }}<el-tag v-if="meta && !meta.enabled" type="info" size="small" class="ml-8">未启用</el-tag></h2>
      <p class="page-desc">{{ meta?.group }} · {{ meta?.description }}</p>
    </div>

    <el-alert
      v-if="meta?.is_customized"
      type="warning" :closable="false" show-icon
      title="当前为自定义提示词"
      :description="`自定义于 ${formatTime(meta?.custom_updated_at)}`"
      class="mb-16"
    />

    <el-card shadow="never" class="editor-card">
      <template #header>
        <div class="editor-header">
          <span>提示词内容</span>
          <el-tag size="small" type="info">{{ placeholderHint }}</el-tag>
        </div>
      </template>

      <el-input
        v-model="draft"
        type="textarea"
        :rows="22"
        resize="vertical"
        class="prompt-textarea"
        maxlength="20000"
        show-word-limit
        placeholder="在此编辑提示词…"
      />

      <div class="placeholder-tip">
        可用占位符（必须全部保留）：<code v-for="p in requiredList" :key="p">{ {{ p }} } </code>
        <span v-if="requiredList.length === 0">本提示词为纯文本，不支持占位符</span>
      </div>
    </el-card>

    <div class="actions">
      <el-button type="primary" :loading="saving" @click="handleSave">确认修改</el-button>
      <el-button :loading="resetting" @click="handleReset">还原系统默认提示词</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Back } from '@element-plus/icons-vue'
import { promptsApi } from '@/api/prompts'
import type { AgentPromptMeta } from '@/types/prompts'
import { AGENT_REQUIRED_PLACEHOLDERS } from '@/utils/promptRegistryMeta'

const route = useRoute()
const agentKey = route.params.agentKey as string
const meta = ref<AgentPromptMeta | null>(null)
const draft = ref('')
const saving = ref(false)
const resetting = ref(false)

const requiredList = computed(() => AGENT_REQUIRED_PLACEHOLDERS[agentKey] || [])
const placeholderHint = computed(() => requiredList.value.length
  ? `${requiredList.value.length} 个必需占位符`
  : '纯文本')

function formatTime(t?: string | null) {
  return t ? new Date(t).toLocaleString() : ''
}

async function load() {
  const res = await promptsApi.getUserPromptsMeta()
  const item = res.data.find((i) => i.agent_key === agentKey)
  if (!item) { ElMessage.error('未找到该提示词'); return }
  meta.value = item
  // 已自定义时显示自定义内容，否则显示系统默认
  draft.value = item.custom_prompt ?? item.default_prompt
}

async function handleSave() {
  try {
    await ElMessageBox.confirm(
      '修改提示词将改变分析报告的生成逻辑，是否确认保存？',
      '确认修改', { type: 'warning', confirmButtonText: '确认保存', cancelButtonText: '取消' },
    )
  } catch { return }
  saving.value = true
  try {
    const res = await promptsApi.saveUserPrompt(agentKey, draft.value)
    ElMessage.success(res.data?.message || '已保存，将于下一次分析生效')
    await load()
  } catch (e: any) {
    const detail = e?.response?.data?.detail
    if (detail && typeof detail === 'object') {
      const parts: string[] = []
      if (detail.missing?.length) parts.push(`缺少占位符：${detail.missing.join(', ')}`)
      if (detail.extra?.length) parts.push(`不支持的占位符：${detail.extra.join(', ')}`)
      if (detail.length) parts.push(detail.length)
      ElMessage.error(parts.join('；') || '提示词校验失败')
    } else {
      ElMessage.error('保存失败')
    }
  } finally { saving.value = false }
}

async function handleReset() {
  try {
    await ElMessageBox.confirm(
      '将清除当前自定义并恢复系统默认提示词，是否继续？',
      '还原系统默认', { type: 'warning', confirmButtonText: '还原', cancelButtonText: '取消' },
    )
  } catch { return }
  resetting.value = true
  try {
    await promptsApi.resetUserPrompt(agentKey)
    ElMessage.success('已还原系统默认提示词')
    await load()
  } catch { ElMessage.error('还原失败') } finally { resetting.value = false }
}

onMounted(load)
</script>

<style lang="scss" scoped>
.prompt-edit { padding: 16px 24px; }
.page-title { margin: 8px 0 8px; font-size: 20px; display: flex; align-items: center; gap: 8px; }
.page-desc { margin: 0 0 16px; color: var(--el-text-color-secondary); }
.mb-16 { margin-bottom: 16px; }
.ml-8 { margin-left: 8px; }
.editor-card { margin-bottom: 16px; }
.editor-header { display: flex; justify-content: space-between; align-items: center; }
.prompt-textarea :deep(textarea) { font-family: 'JetBrains Mono', Consolas, monospace; font-size: 13px; line-height: 1.6; }
.placeholder-tip { margin-top: 12px; font-size: 12px; color: var(--el-text-color-secondary); }
.placeholder-tip code { background: var(--el-fill-color); padding: 1px 4px; border-radius: 3px; margin-right: 4px; }
.actions { display: flex; gap: 12px; }
</style>
