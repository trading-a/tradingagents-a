<template>
  <div class="register-wrapper">
    <div class="register-card">
      <div class="register-header">
        <img src="/logo.svg" alt="TradingAgents-A" class="logo" />
        <h2 class="register-title">注册 TradingAgents-A</h2>
        <p class="register-subtitle">创建账号，领取 500 点体验金</p>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" size="large" @submit.prevent="handleRegister">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名（3-50字符）" prefix-icon="User" />
        </el-form-item>
        <el-form-item prop="email">
          <el-input v-model="form.email" placeholder="邮箱地址" prefix-icon="Message" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码（至少6位）" prefix-icon="Lock" show-password />
        </el-form-item>
        <el-form-item prop="confirm_password">
          <el-input v-model="form.confirm_password" type="password" placeholder="确认密码" prefix-icon="Lock" show-password />
        </el-form-item>
        <el-form-item prop="agreement">
          <el-checkbox v-model="form.agreement">
            我已阅读并同意 <a href="#" @click.prevent>《用户服务协议》</a>
          </el-checkbox>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" native-type="submit" :loading="loading" style="width:100%">
            注册
          </el-button>
        </el-form-item>
      </el-form>
      <div class="register-footer">
        已有账号？<router-link to="/login">立即登录</router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()
const formRef = ref()
const loading = ref(false)

const form = reactive({
  username: '',
  email: '',
  password: '',
  confirm_password: '',
  agreement: false,
})

const validateConfirmPassword = (_rule: any, value: string, callback: any) => {
  if (value !== form.password) {
    callback(new Error('两次密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名需3-50字符', trigger: 'blur' },
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email' as const, message: '邮箱格式不正确', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少6位', trigger: 'blur' },
  ],
  confirm_password: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' },
  ],
  agreement: [
    {
      validator: (_rule: any, value: boolean, callback: any) => {
        if (!value) callback(new Error('请同意用户协议'))
        else callback()
      },
      trigger: 'change',
    },
  ],
}

const handleRegister = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    await authStore.register({
      username: form.username,
      email: form.email,
      password: form.password,
      confirm_password: form.confirm_password,
      agreement: form.agreement,
    })
    ElMessage.success('注册成功，已赠送体验金')
    router.push('/dashboard')
  } catch (e: any) {
    const msg = e?.response?.data?.detail || e?.message || '注册失败'
    ElMessage.error(msg)
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.register-wrapper {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: calc(100vh - 64px - 300px);
  padding: 40px 20px;
  background: var(--el-bg-color-page);
}
.register-card {
  width: 440px;
  padding: 40px;
  background: var(--el-bg-color);
  box-shadow: 0 2px 12px rgba(0,0,0,0.08);
}
.register-header {
  text-align: center;
  margin-bottom: 28px;

  .logo {
    width: 48px;
    height: 48px;
    margin-bottom: 12px;
  }
}
.register-title {
  text-align: center;
  margin: 0 0 8px 0;
  font-size: 22px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}
.register-subtitle {
  font-size: 14px;
  color: var(--el-text-color-secondary);
  margin: 0;
}
.register-footer {
  text-align: center;
  margin-top: 20px;
  font-size: 14px;
  color: var(--el-text-color-secondary);

  a {
    color: var(--el-color-primary);
    font-weight: 500;
    text-decoration: none;
  }
}
</style>
