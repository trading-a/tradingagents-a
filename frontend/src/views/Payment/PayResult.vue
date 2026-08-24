<template>
  <div class="pay-result-page">
    <el-card class="result-card">
      <el-result
        icon="success"
        title="支付已完成"
        sub-title="积分到账可能有数秒延迟，请稍后在余额页查看"
      >
        <template #extra>
          <el-button type="primary" size="large" @click="goBalance">查看我的余额</el-button>
        </template>
      </el-result>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

// 纯静态提示页：支付平台同步跳转（returnUrl）落地，不解析/不校验带回的 query 参数
const router = useRouter()

function goBalance() {
  router.push('/billing/transactions')
}
</script>

<style scoped lang="scss">
.pay-result-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
}

.result-card {
  width: 480px;
  max-width: calc(100vw - 32px);
}
</style>
