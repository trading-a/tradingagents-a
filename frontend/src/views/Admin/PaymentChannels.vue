<template>
  <div class="admin-payment-channels">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">支付渠道配置</span>
          <el-button :icon="Refresh" @click="loadChannels" :loading="loading">刷新</el-button>
        </div>
      </template>

      <el-table :data="channels" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="channel_key" label="渠道标识" width="130" />
        <el-table-column label="显示名称" width="160">
          <template #default="{ row }">
            <el-input v-model="row.display_name" size="small" placeholder="输入显示名称" />
          </template>
        </el-table-column>
        <el-table-column label="启用" width="80" align="center">
          <template #default="{ row }">
            <el-switch v-model="row.is_enabled" size="small" />
          </template>
        </el-table-column>
        <el-table-column label="优先级" width="100" align="center">
          <template #default="{ row }">
            <el-input-number v-model="row.priority" :min="0" :max="999" size="small" controls-position="right" style="width: 80px" />
          </template>
        </el-table-column>
        <el-table-column label="凭据配置" min-width="200">
          <template #default="{ row }">
            <div class="credentials-info">
              <template v-if="row.credentials && Object.keys(row.credentials).length > 0">
                <el-tag v-for="(val, key) in row.credentials" :key="key" size="small" :type="val === '***' ? 'success' : 'info'" class="cred-tag">
                  {{ key }}: {{ val === '***' ? '已配置' : (val == null ? '未配置' : val) }}
                </el-tag>
              </template>
              <span v-else class="no-cred">未配置凭据</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="openEditDialog(row)">编辑凭据</el-button>
            <el-button size="small" link @click="testChannel(row)" :loading="row._testing">测试</el-button>
            <el-button type="success" size="small" link @click="saveChannel(row)" :loading="row._saving">保存</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 编辑凭据对话框 -->
    <el-dialog v-model="credDialogVisible" :title="`编辑凭据: ${editingChannel?.channel_key}`" width="600px" :close-on-click-modal="false">
      <el-form v-if="editingChannel" label-width="140px">
        <el-form-item v-for="(val, key) in editingChannel.credentials" :key="key" :label="key">
          <el-input
            v-if="key === 'gateway_urls'"
            v-model="editingChannel.credentials[key]"
            type="textarea"
            :rows="3"
            placeholder="支付平台域名列表，一行一个，如 http://apidev.weimapay.com"
          />
          <el-input
            v-else
            v-model="editingChannel.credentials[key]"
            :type="val === '***' || key.includes('private') || key.includes('secret') || key.includes('key') ? 'password' : 'text'"
            :placeholder="val === '***' ? '已配置（输入新值覆盖，留空保持不变）' : '请输入'"
            show-password
          />
        </el-form-item>
      </el-form>
      <div v-else class="no-channel">请先选择渠道</div>
      <template #footer>
        <el-button @click="credDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveCredentials">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { adminGetChannels, adminUpdateChannel, adminTestChannel, type AdminPaymentChannel } from '@/api/payment'

const loading = ref(false)
const channels = ref<AdminPaymentChannel[]>([])

const credDialogVisible = ref(false)
const editingChannel = ref<AdminPaymentChannel | null>(null)

// 各渠道的预期凭据字段（编辑对话框按此列表渲染，缺 key 自动补空字符串）
const CHANNEL_CREDENTIAL_FIELDS: Record<string, string[]> = {
  wechat_native: ['mch_id', 'app_id', 'api_v3_key', 'cert_serial_no', 'private_key', 'wechat_public_key_id', 'wechat_public_key'],
  alipay_page: ['app_id', 'app_private_key', 'alipay_public_key'],
  scan_pay: ['mid', 'secret_key', 'gateway_urls', 'notify_url', 'return_url'],
}

// 缺省凭据字段的预填默认值（编辑对话框中该字段为空时显示，保存即持久化）
const CHANNEL_CREDENTIAL_DEFAULTS: Record<string, Record<string, string>> = {
  scan_pay: {
    notify_url: 'http://localhost:8000/api/payment/notify/scan_pay',
    return_url: 'http://localhost:3000/payment/result',
  },
}

async function loadChannels() {
  loading.value = true
  try {
    const res = await adminGetChannels()
    if (res.success) channels.value = res.data.map(ch => ({ ...ch, _saving: false, _testing: false }))
  } catch (e) {
    console.error('加载渠道失败:', e)
  } finally {
    loading.value = false
  }
}

function openEditDialog(row: AdminPaymentChannel) {
  const clone = JSON.parse(JSON.stringify(row))
  // 确保预期字段存在（新建/seed 渠道 credentials 可能为空或残缺），缺省字段预填默认值
  const expected = CHANNEL_CREDENTIAL_FIELDS[row.channel_key] || []
  const defaults = CHANNEL_CREDENTIAL_DEFAULTS[row.channel_key] || {}
  for (const key of expected) {
    if (!(key in clone.credentials) || clone.credentials[key] === '' || clone.credentials[key] == null) {
      clone.credentials[key] = defaults[key] ?? ''
    }
  }
  editingChannel.value = clone
  // gateway_urls：数组 → 多行文本（一行一个域名）便于编辑
  if (Array.isArray(clone.credentials.gateway_urls)) {
    clone.credentials.gateway_urls = clone.credentials.gateway_urls.join('\n')
  }
  credDialogVisible.value = true
}

async function saveCredentials() {
  if (!editingChannel.value) return
  const ch = editingChannel.value
  // 过滤空字符串：空值或 MASK 不传给后端（保留现有值）
  const cleanedCredentials: Record<string, any> = {}
  for (const [k, v] of Object.entries(ch.credentials)) {
    if (v === '' || v === '***' || v == null) continue
    if (k === 'gateway_urls' && typeof v === 'string') {
      // 多行文本 → 数组（去空行/首尾空格）
      const urls = v.split('\n').map(s => s.trim()).filter(Boolean)
      if (urls.length) cleanedCredentials[k] = urls
      continue
    }
    cleanedCredentials[k] = v
  }
  try {
    const res = await adminUpdateChannel(ch.channel_key, {
      credentials: cleanedCredentials,
      is_enabled: ch.is_enabled,
      priority: ch.priority,
      display_name: ch.display_name,
    })
    if (res.success) {
      ElMessage.success('配置已保存')
      credDialogVisible.value = false
      loadChannels()
    }
  } catch (e: any) {
    ElMessage.error(e?.message || '保存失败')
  }
}

async function saveChannel(row: any) {
  row._saving = true
  try {
    const res = await adminUpdateChannel(row.channel_key, {
      is_enabled: row.is_enabled,
      priority: row.priority,
      display_name: row.display_name,
    })
    if (res.success) ElMessage.success('已保存')
  } catch (e: any) {
    ElMessage.error(e?.message || '保存失败')
  } finally {
    row._saving = false
  }
}

async function testChannel(row: any) {
  row._testing = true
  try {
    const res = await adminTestChannel(row.channel_key)
    if (res.success) {
      ElMessage.success(res.message)
    } else {
      ElMessage.warning(res.message)
    }
  } catch (e: any) {
    ElMessage.error(e?.message || '测试失败')
  } finally {
    row._testing = false
  }
}

onMounted(() => loadChannels())
</script>

<style scoped lang="scss">
.card-header { display: flex; justify-content: space-between; align-items: center; .title { font-size: 16px; font-weight: 600; } }
.credentials-info { display: flex; flex-wrap: wrap; gap: 4px; .cred-tag { margin: 2px; } .no-cred { color: #909399; font-size: 13px; } }
.no-channel { text-align: center; padding: 40px; color: #909399; }
</style>
