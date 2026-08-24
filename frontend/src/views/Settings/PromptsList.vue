<template>
  <div class="prompts-list">
    <div class="page-header">
      <h2 class="page-title">自定义提示词</h2>
      <p class="page-desc">
        自定义提示词仅对当前账号的分析生效；未配置的 agent 使用系统默认提示词。修改提示词会改变分析报告的生成逻辑。
      </p>
    </div>

    <el-alert
      type="info"
      :closable="false"
      show-icon
      title="提示"
      description="13 个分析子 agent 均可单独定制提示词。A股市场分析师暂未接入主分析流程，其修改当前不会生效。"
      class="mb-16"
    />

    <div v-loading="loading">
      <el-card v-for="group in grouped" :key="group.name" class="group-card" shadow="never">
        <template #header>
          <span class="group-title">{{ group.name }}</span>
        </template>
        <div class="agent-row" v-for="item in group.items" :key="item.agent_key" @click="goEdit(item.agent_key)">
          <div class="agent-info">
            <div class="agent-name">
              {{ item.name }}
              <el-tag v-if="!item.enabled" type="info" size="small">未启用</el-tag>
            </div>
            <div class="agent-desc">{{ item.description }}</div>
          </div>
          <div class="agent-status">
            <el-tag v-if="item.is_customized" type="warning" size="small">
              已自定义{{ item.custom_updated_at ? ' · ' + formatTime(item.custom_updated_at) : '' }}
            </el-tag>
            <el-tag v-else type="info" size="small">系统默认</el-tag>
            <el-icon class="arrow"><ArrowRight /></el-icon>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowRight } from '@element-plus/icons-vue'
import { promptsApi } from '@/api/prompts'
import type { AgentPromptMeta } from '@/types/prompts'

const router = useRouter()
const loading = ref(false)
const list = ref<AgentPromptMeta[]>([])

const grouped = computed(() => {
  const order = ['分析师', '研究员', '决策', '风控']
  return order.map((name) => ({
    name,
    items: list.value.filter((i) => i.group === name),
  })).filter((g) => g.items.length > 0)
})

function formatTime(t: string) {
  return new Date(t).toLocaleDateString()
}

function goEdit(agentKey: string) {
  router.push(`/settings/prompts/${agentKey}`)
}

onMounted(async () => {
  loading.value = true
  try {
    const res = await promptsApi.getUserPromptsMeta()
    list.value = res.data
  } catch (e) {
    ElMessage.error('加载提示词列表失败')
  } finally {
    loading.value = false
  }
})
</script>

<style lang="scss" scoped>
.prompts-list { padding: 16px 24px; }
.page-title { margin: 0 0 8px; font-size: 20px; }
.page-desc { margin: 0 0 16px; color: var(--el-text-color-secondary); }
.mb-16 { margin-bottom: 16px; }
.group-card { margin-bottom: 16px; }
.group-title { font-weight: 600; }
.agent-row {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 8px; cursor: pointer; border-radius: 6px;
  &:hover { background: var(--el-fill-color-light); }
  & + .agent-row { border-top: 1px solid var(--el-border-color-lighter); }
}
.agent-name { font-weight: 500; display: flex; align-items: center; gap: 8px; }
.agent-desc { margin-top: 4px; font-size: 13px; color: var(--el-text-color-secondary); }
.agent-status { display: flex; align-items: center; gap: 8px; }
.arrow { color: var(--el-text-color-secondary); }
</style>
