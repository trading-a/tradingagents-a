<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { apiTokensApi } from '@/api/apiTokens'
import type { ApiTokenItem, McpSkill, PublicConfig } from '@/types/apiTokens'

const loading = ref(false)
const creating = ref(false)
const tokens = ref<ApiTokenItem[]>([])
const skills = ref<McpSkill[]>([])
const publicConfig = ref<PublicConfig | null>(null)
const newTokenName = ref('')
const dialogVisible = ref(false)
const createdToken = ref('')

// —— 连接状态 ——
const mcpUrl = computed(() => publicConfig.value?.mcp_server_url ?? '...')
const statusText = computed(() =>
  publicConfig.value ? '在线' : '离线',
)

async function loadConfig() {
  try {
    const res = await apiTokensApi.getPublicConfig()
    publicConfig.value = res.data
  } catch {
    publicConfig.value = null
  }
}

async function loadSkills() {
  try {
    const res = await apiTokensApi.getMcpSkills()
    skills.value = res.data.skills
  } catch {
    skills.value = []
  }
}

// —— Token 管理 ——
async function loadTokens() {
  loading.value = true
  try {
    const res = await apiTokensApi.listTokens()
    tokens.value = res.data.tokens
  } finally {
    loading.value = false
  }
}

async function onCreateToken() {
  creating.value = true
  try {
    const res = await apiTokensApi.createToken(newTokenName.value.trim())
    createdToken.value = res.data.token
    dialogVisible.value = true
    newTokenName.value = ''
    await loadTokens()
  } finally {
    creating.value = false
  }
}

function maskToken(token: string) {
  if (token.length <= 12) return token
  return `${token.slice(0, 6)}...${token.slice(-4)}`
}

async function onRevoke(item: ApiTokenItem) {
  await ElMessageBox.confirm(
    `吊销后该 Token 立即失效并删除，确定吊销「${item.name || maskToken(item.token)}」吗？`,
    '吊销确认',
    { type: 'warning' },
  )
  await apiTokensApi.revokeToken(item.id)
  ElMessage.success('已删除')
  await loadTokens()
}

function copyText(text: string, tip: string) {
  navigator.clipboard.writeText(text)
  ElMessage.success(tip)
}

// —— 配置片段（Token 自动内嵌 / 无则占位） ——
const effectiveToken = computed(() => createdToken.value || '{{TOKEN}}')

// MCP 服务端 Streamable HTTP 端点实际挂在 /mcp（mcp_server_url 是裸地址）
const mcpEndpoint = computed(() =>
  `${(mcpUrl.value || '').replace(/\/+$/, '')}/mcp`,
)

const claudeDesktopConfig = computed(() =>
  JSON.stringify(
    {
      mcpServers: {
        tradingagents: {
          url: mcpEndpoint.value,
          headers: { Authorization: `Bearer ${effectiveToken.value}` },
        },
      },
    },
    null,
    2,
  ),
)

const cursorConfig = computed(() =>
  JSON.stringify(
    {
      mcpServers: {
        tradingagents: {
          url: mcpEndpoint.value,
          headers: { Authorization: `Bearer ${effectiveToken.value}` },
        },
      },
    },
    null,
    2,
  ),
)

function useLatestToken() {
  // 若已有生成但未复制的新 Token，先复制它
  if (createdToken.value) {
    copyText(createdToken.value, 'Token 已复制')
  }
}

onMounted(() => {
  loadConfig()
  loadTokens()
  loadSkills()
})
</script>

<template>
  <div class="mcp-connection">
    <h2>MCP 连接</h2>
    <p class="desc">把你的 AI 助手（Claude Desktop / Cursor 等）接入本平台，即可调用股票分析能力。</p>

    <el-card class="block">
      <template #header>① 连接状态</template>
      <el-descriptions :column="1" border>
        <el-descriptions-item label="MCP Server 地址">{{ mcpUrl }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="publicConfig ? 'success' : 'info'">{{ statusText }}</el-tag>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card class="block">
      <template #header>② API Token 管理</template>
      <div class="token-create">
        <el-input v-model="newTokenName" placeholder="给 Token 起个名字（可选）" style="width: 240px" />
        <el-button type="primary" :loading="creating" @click="onCreateToken">生成 Token</el-button>
      </div>
      <el-table :data="tokens" v-loading="loading" style="margin-top: 12px">
        <el-table-column prop="name" label="名称" />
        <el-table-column label="Token">
          <template #default="{ row }">
            <span style="margin-right: 8px">{{ maskToken(row.token) }}</span>
            <el-button size="small" @click="copyText(row.token, 'Token 已复制')">复制</el-button>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" />
        <el-table-column label="最近使用">
          <template #default="{ row }">{{ row.last_used_at || '—' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button size="small" type="danger" @click="onRevoke(row)">吊销</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card class="block">
      <template #header>③ 一键复制 MCP 配置</template>
      <p v-if="!createdToken" class="warn">
        尚未生成 Token，配置中将以 <code>{{ '{' }}{{ '{' }}TOKEN{{ '}' }}{{ '}' }}</code> 占位，请先生成并复制。
      </p>
      <el-button size="small" @click="useLatestToken">复制刚生成的 Token</el-button>

      <h4>Claude Desktop（claude_desktop_config.json）</h4>
      <pre class="code-block">{{ claudeDesktopConfig }}</pre>
      <el-button size="small" @click="copyText(claudeDesktopConfig, 'Claude Desktop 配置已复制')">复制</el-button>

      <h4>Hermes / Cursor 等（.mcp.json / config.yaml）</h4>
      <pre class="code-block">{{ cursorConfig }}</pre>
      <el-button size="small" @click="copyText(cursorConfig, '配置已复制')">复制</el-button>
    </el-card>

    <el-card class="block">
      <template #header>④ MCP 技能（供 AI Agent 下载使用）</template>
      <p class="desc">以下技能是 MCP 功能的配套使用指南，复制后可配置到你的 AI Agent。</p>
      <div v-for="skill in skills" :key="skill.name" style="margin-bottom: 16px">
        <h4>{{ skill.name }}</h4>
        <p class="desc">{{ skill.description }}</p>
        <pre class="code-block" style="max-height: 320px; overflow: auto">{{ skill.content_md }}</pre>
        <el-button size="small" @click="copyText(skill.content_md, `已复制 ${skill.name}`)">复制 {{ skill.name }}</el-button>
      </div>
      <el-divider />
      <h4>配置教程</h4>
      <ol>
        <li><b>Claude Code</b>：把上面每个 skill 的代码分别保存为 <code>.claude/skills/tradingagents-analysis.md</code> 与 <code>.claude/skills/tradingagents-reports.md</code>，重启后即可被识别。</li>
        <li><b>其他 AI Agent（Hermes / Cursor 等）</b>：把对应 skill 的代码粘贴为该 Agent 的系统指令 / 自定义指令。</li>
      </ol>
    </el-card>

    <el-card class="block">
      <template #header>⑤ 使用说明</template>
      <ol>
        <li>在「② API Token 管理」生成一个 Token（可随时在列表中复制）。</li>
        <li>选择你的客户端，复制对应配置片段，把 <code>{{ '{' }}{{ '{' }}TOKEN{{ '}' }}{{ '}' }}</code> 替换为你的 Token（若刚生成 Token，页面会自动内嵌）。</li>
        <li>填入客户端 MCP 配置，重启客户端。</li>
        <li>之后即可用自然语言要求助手「分析 600519」等。</li>
      </ol>
    </el-card>

    <el-dialog v-model="dialogVisible" title="Token 生成成功" width="480px">
      <p>已复制到下方输入框，可随时在上方列表中复制该 Token。</p>
      <el-input :model-value="createdToken" readonly>
        <template #append>
          <el-button @click="copyText(createdToken, 'Token 已复制')">复制</el-button>
        </template>
      </el-input>
      <template #footer>
        <el-button type="primary" @click="dialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.mcp-connection {
  max-width: 900px;
  margin: 0 auto;
}
.desc { color: var(--el-text-color-secondary); }
.block { margin-bottom: 16px; }
.token-create { display: flex; gap: 8px; }
.code-block {
  background: var(--el-fill-color-light);
  padding: 12px;
  border-radius: 6px;
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-all;
}
.warn { color: var(--el-color-warning); }
</style>
