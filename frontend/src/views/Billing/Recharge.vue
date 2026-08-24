<template>
  <div class="recharge-page">
    <el-card class="recharge-card">
      <template #header>
        <div class="card-header">
          <span class="title">积分充值</span>
        </div>
      </template>

      <!-- 套餐选择 -->
      <div class="section">
        <h3 class="section-title">选择充值套餐</h3>
        <el-row :gutter="16">
          <el-col v-for="pkg in packages" :key="pkg._id" :xs="24" :sm="12" :md="8" :lg="6">
            <div
              class="package-card"
              :class="{ selected: selectedPackage?._id === pkg._id }"
              @click="selectedPackage = pkg"
            >
              <div class="package-name">{{ pkg.name }}</div>
              <div class="package-amount">
                <span class="currency">¥</span>
                <span class="value">{{ (pkg.amount_fen / 100).toFixed(2) }}</span>
              </div>
              <div class="package-points">
                {{ pkg.points + pkg.bonus_points }} 积分
                <span v-if="pkg.bonus_points > 0" class="bonus-tag">含赠送 {{ pkg.bonus_points }} 分</span>
              </div>
              <div v-if="pkg.tag" class="package-tag">{{ pkg.tag }}</div>
            </div>
          </el-col>
        </el-row>
        <el-empty v-if="packages.length === 0" description="暂无可用套餐" />
      </div>

      <!-- 支付方式 -->
      <div class="section" v-if="packages.length > 0">
        <h3 class="section-title">选择支付方式</h3>
        <el-radio-group v-model="selectedChannelKey" class="channel-group">
          <el-radio
            v-for="ch in channels"
            :key="ch.channel_key"
            :value="ch.channel_key"
            class="channel-radio"
          >
            {{ ch.display_name || ch.channel_key }}
          </el-radio>
        </el-radio-group>
        <el-empty v-if="channels.length === 0" description="暂无可用支付方式" />
      </div>

      <!-- 扫码方式（仅扫码支付渠道） -->
      <div class="section" v-if="selectedChannelKey === 'scan_pay'">
        <h3 class="section-title">选择扫码方式</h3>
        <el-radio-group v-model="scanType">
          <el-radio :value="1">微信扫码</el-radio>
          <el-radio :value="2">支付宝扫码</el-radio>
        </el-radio-group>
      </div>

      <!-- 支付按钮 -->
      <div class="section" v-if="selectedPackage && selectedChannelKey">
        <el-button
          type="primary"
          size="large"
          :loading="creating"
          :disabled="!selectedPackage || !selectedChannelKey || payingStatus === 'paying'"
          @click="handlePay"
        >
          {{ payingStatus === 'paying' ? '正在支付…' : `立即支付 ¥${((selectedPackage?.amount_fen || 0) / 100).toFixed(2)}` }}
        </el-button>

        <!-- form_post 渠道的支付状态提示（不用弹窗） -->
        <div class="paying-status" v-if="payingStatus !== 'idle'">
          <el-alert v-if="payingStatus === 'paying'" type="info" :closable="false" show-icon>
            <template #title>
              请在新打开的窗口完成支付
              <el-link type="primary" class="cancel-link" @click="cancelPaying">取消/重新选择</el-link>
            </template>
          </el-alert>
          <el-alert
            v-if="payingStatus === 'paid'"
            title="已支付成功，积分已到账"
            type="success" :closable="false" show-icon
          />
          <el-alert
            v-if="payingStatus === 'expired'"
            title="订单已过期，请重新下单"
            type="warning" :closable="false" show-icon
          />
        </div>
      </div>
    </el-card>

    <!-- 二维码弹窗 -->
    <el-dialog
      v-model="qrVisible"
      title="扫码支付"
      width="400px"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      @close="closeQrDialog"
    >
      <div class="qr-container">
        <div v-if="qrContent" class="qr-wrapper">
          <canvas ref="qrCanvas"></canvas>
        </div>
        <div class="qr-info">
          <p class="qr-amount">支付金额: <strong>¥{{ ((selectedPackage?.amount_fen || 0) / 100).toFixed(2) }}</strong></p>
          <p class="qr-expire">有效期至: {{ expireTimeText }}</p>
          <p class="qr-tip">请使用{{ selectedChannelName }}扫码支付</p>
        </div>
        <div class="qr-status">
          <el-alert
            v-if="qrStatus === 'pending'"
            title="等待支付..."
            type="info"
            :closable="false"
            show-icon
          />
          <el-alert
            v-if="qrStatus === 'paid'"
            title="支付成功！积分已到账"
            type="success"
            :closable="false"
            show-icon
          />
          <el-alert
            v-if="qrStatus === 'expired'"
            title="二维码已过期，请重新下单"
            type="warning"
            :closable="false"
            show-icon
          />
        </div>
      </div>
      <template #footer v-if="qrStatus === 'paid'">
        <el-button type="primary" @click="closeQrDialog">完成</el-button>
      </template>
      <template #footer v-if="qrStatus === 'expired'">
        <el-button @click="closeQrDialog">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  getChannels, getPackages, createOrder, getOrderStatus,
  type PaymentChannelItem, type RechargePackageItem
} from '@/api/payment'

const channels = ref<PaymentChannelItem[]>([])
const packages = ref<RechargePackageItem[]>([])
const selectedPackage = ref<RechargePackageItem | null>(null)
const selectedChannelKey = ref('')
const creating = ref(false)

// 扫码支付子选项
const scanType = ref<1 | 2>(1)
const payMode = ref<'qrcode' | 'form_post'>('qrcode')
// form_post 渠道的内联支付状态（qrcode 渠道用弹窗 qrStatus）
const payingStatus = ref<'idle' | 'paying' | 'paid' | 'expired'>('idle')

// 二维码弹窗
const qrVisible = ref(false)
const qrContent = ref('')
const qrOrderNo = ref('')
const qrStatus = ref<'pending' | 'paid' | 'expired'>('pending')
const expireTimeText = ref('')
const qrCanvas = ref<HTMLCanvasElement | null>(null)
let pollTimer: ReturnType<typeof setInterval> | null = null
let _qrRendered = false

// 动态 import qrcode
let QRCodeLib: any = null
async function loadQRCode() {
  if (!QRCodeLib) {
    QRCodeLib = await import('qrcode')
  }
  return QRCodeLib
}

const selectedChannelName = computed(() => {
  const ch = channels.value.find(c => c.channel_key === selectedChannelKey.value)
  return ch?.display_name || selectedChannelKey.value
})

// 默认选中第一个（后端已按 priority 降序排列）
watch(channels, (list) => {
  if (list.length > 0 && !selectedChannelKey.value) {
    selectedChannelKey.value = list[0].channel_key
  }
})

async function loadData() {
  try {
    const [chRes, pkgRes] = await Promise.all([
      getChannels(),
      getPackages(),
    ])
    if (chRes.success) channels.value = chRes.data
    if (pkgRes.success) {
      packages.value = pkgRes.data
      if (pkgRes.data.length === 1) selectedPackage.value = pkgRes.data[0]
    }
  } catch (e) {
    console.error('加载支付数据失败:', e)
  }
}

/** 以隐藏 form POST 新窗口打开支付平台下单页 */
function submitPayForm(actionUrl: string, fields: Record<string, string | number>) {
  const form = document.createElement('form')
  form.method = 'POST'
  form.action = actionUrl
  form.target = '_blank'
  for (const [k, v] of Object.entries(fields)) {
    const input = document.createElement('input')
    input.type = 'hidden'
    input.name = k
    input.value = String(v)
    form.appendChild(input)
  }
  document.body.appendChild(form)
  form.submit()
  document.body.removeChild(form)
}

/** 手动退出"正在支付"等待态 */
function cancelPaying() {
  stopPolling()
  payingStatus.value = 'idle'
}

async function handlePay() {
  if (!selectedPackage.value || !selectedChannelKey.value) return
  try {
    creating.value = true
    payingStatus.value = 'idle'
    const res = await createOrder({
      package_id: selectedPackage.value._id,
      channel_key: selectedChannelKey.value,
      ...(selectedChannelKey.value === 'scan_pay' ? { scan_type: scanType.value } : {}),
    })
    if (res.success) {
      payMode.value = res.data.pay_mode || 'qrcode'
      qrOrderNo.value = res.data.order_no
      if (payMode.value === 'form_post') {
        // 新窗口打开支付平台页面，本页进入"正在支付"轮询
        submitPayForm(res.data.action_url || '', res.data.fields || {})
        payingStatus.value = 'paying'
        startPolling()
      } else {
        qrContent.value = res.data.qr_content
        qrStatus.value = 'pending'
        qrVisible.value = true
        if (res.data.expired_at) {
          const d = new Date(res.data.expired_at)
          expireTimeText.value = d.toLocaleString()
        }
      }
    }
  } catch (e: any) {
    ElMessage.error(e?.message || '创建订单失败')
  } finally {
    creating.value = false
  }
}

async function renderQR() {
  if (_qrRendered || !qrContent.value || !qrCanvas.value) return
  try {
    const QRCode = await loadQRCode()
    await QRCode.toCanvas(qrCanvas.value, qrContent.value, {
      width: 256,
      margin: 2,
      color: { dark: '#000000', light: '#ffffff' },
    })
    _qrRendered = true
  } catch (e) {
    console.error('QR渲染失败:', e)
  }
}

watch(qrVisible, async (v) => {
  if (v) {
    await nextTick()
    await renderQR()
    startPolling()
  }
})

function startPolling() {
  stopPolling()
  pollTimer = setInterval(async () => {
    try {
      const res = await getOrderStatus(qrOrderNo.value)
      if (!res.success) return
      if (res.data.status === 'paid') {
        stopPolling()
        if (payMode.value === 'form_post') payingStatus.value = 'paid'
        else qrStatus.value = 'paid'
        ElMessage.success(`支付成功！已到账 ${res.data.points} 积分`)
      } else if (res.data.status === 'expired') {
        stopPolling()
        if (payMode.value === 'form_post') payingStatus.value = 'expired'
        else qrStatus.value = 'expired'
      }
    } catch (e) {
      console.error('轮询失败:', e)
    }
  }, 3000)
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

function closeQrDialog() {
  stopPolling()
  qrVisible.value = false
  qrContent.value = ''
  qrOrderNo.value = ''
  _qrRendered = false
}

onMounted(() => {
  loadData()
})

onUnmounted(() => {
  stopPolling()
})
</script>

<style scoped lang="scss">
.recharge-page {
  max-width: 960px;
  margin: 0 auto;
}

.recharge-card {
  // border-radius 使用 Element Plus 默认
}

.card-header .title {
  font-size: 18px;
  font-weight: 600;
}

.section {
  margin-bottom: 24px;
}

.section-title {
  font-size: 15px;
  font-weight: 500;
  margin-bottom: 12px;
  color: #303133;
}

.package-card {
  border: 2px solid #e4e7ed;
  padding: 20px 16px;
  margin-bottom: 16px;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.3s;
  position: relative;

  &:hover { border-color: #409eff; }

  &.selected {
    border-color: #409eff;
    background: #ecf5ff;
  }

  .package-name {
    font-size: 14px;
    color: #606266;
    margin-bottom: 8px;
  }

  .package-amount {
    .currency { font-size: 18px; color: #f56c6c; }
    .value { font-size: 32px; font-weight: 700; color: #f56c6c; }
  }

  .package-points {
    font-size: 14px;
    color: #909399;
    margin-top: 8px;
    .bonus-tag {
      color: #e6a23c;
      font-size: 12px;
      margin-left: 8px;
    }
  }

  .package-tag {
    position: absolute;
    top: 8px;
    right: 8px;
    background: #f56c6c;
    color: #fff;
    font-size: 11px;
    padding: 2px 6px;
  }
}

.channel-group {
  .channel-radio {
    margin-right: 24px;
    margin-bottom: 8px;
  }
}

.qr-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;

  .qr-wrapper canvas {
    border: 1px solid #e4e7ed;
    padding: 8px;
  }

  .qr-info {
    text-align: center;
    line-height: 1.8;
    font-size: 14px;
    color: #606266;

    .qr-amount strong { color: #f56c6c; }
    .qr-expire { font-size: 12px; color: #909399; }
    .qr-tip { font-size: 13px; color: #409eff; }
  }

  .qr-status {
    width: 100%;
  }
}

.paying-status {
  margin-top: 16px;
  max-width: 480px;

  .cancel-link {
    margin-left: 12px;
    font-size: 13px;
  }
}
</style>
