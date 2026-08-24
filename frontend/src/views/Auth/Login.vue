<template>
  <div class="login-wrapper">
    <div class="login-card-container">
      <div class="login-header">
        <img src="/logo.svg" alt="TradingAgents-A" class="logo" />
        <h1 class="title">登录 TradingAgents-A</h1>
        <p class="subtitle">欢迎回来，继续你的 AI 投资分析之旅</p>
      </div>

      <el-card class="login-card" shadow="always">
        <el-form
          :model="loginForm"
          :rules="loginRules"
          ref="loginFormRef"
          label-position="top"
          size="large"
        >
          <el-form-item label="用户名 / 邮箱" prop="username">
            <el-input
              v-model="loginForm.username"
              placeholder="请输入用户名或邮箱"
              prefix-icon="User"
            />
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="loginForm.password"
              type="password"
              placeholder="请输入密码"
              prefix-icon="Lock"
              show-password
              @keyup.enter="handleLogin"
            />
          </el-form-item>

          <el-form-item>
            <div class="form-options">
              <el-checkbox v-model="loginForm.rememberMe">
                记住我
              </el-checkbox>
              <router-link to="/forgot-password" class="forgot-link">
                忘记密码？
              </router-link>
            </div>
          </el-form-item>

          <el-form-item>
            <el-button
              type="primary"
              size="large"
              style="width: 100%"
              :loading="loginLoading"
              @click="handleLogin"
            >
              登录
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <div class="register-link">
        还没有账号？<router-link to="/register">立即注册</router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const loginFormRef = ref()
const loginLoading = ref(false)

const loginForm = reactive({
  username: '',
  password: '',
  rememberMe: false
})

const loginRules = {
  username: [
    { required: true, message: '请输入用户名或邮箱', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ]
}

const handleLogin = async () => {
  if (loginLoading.value) {
    console.log('Login request in progress, skipping duplicate click')
    return
  }

  try {
    await loginFormRef.value.validate()

    loginLoading.value = true
    console.log('Starting login process...')

    const success = await authStore.login({
      username: loginForm.username,
      password: loginForm.password
    })

    if (success) {
      console.log('Login successful')
      ElMessage.success('登录成功')

      const redirectPath = authStore.getAndClearRedirectPath()
      console.log('Redirecting to:', redirectPath)
      router.push(redirectPath)
    } else {
      ElMessage.error('用户名或密码错误')
    }

  } catch (error) {
    const err = error as Error
    console.error('Login failed:', err)
    if (err.message && !err.message.includes('validate')) {
      ElMessage.error('登录失败，请重试')
    }
  } finally {
    loginLoading.value = false
  }
}
</script>

<style lang="scss" scoped>
.login-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: calc(100vh - 64px - 300px);
  padding: 40px 20px;
  background: var(--el-bg-color-page);
}

.login-card-container {
  width: 100%;
  max-width: 420px;
}

.login-header {
  text-align: center;
  margin-bottom: 28px;

  .logo {
    width: 56px;
    height: 56px;
    margin-bottom: 16px;
  }

  .title {
    font-size: 24px;
    font-weight: 700;
    margin: 0 0 8px 0;
    color: var(--el-text-color-primary);
  }

  .subtitle {
    font-size: 14px;
    color: var(--el-text-color-secondary);
    margin: 0;
  }
}

.login-card {
  .form-options {
    display: flex;
    justify-content: space-between;
    align-items: center;
    width: 100%;
  }

  .forgot-link {
    color: var(--el-color-primary);
    font-size: 14px;
    text-decoration: none;

    &:hover { text-decoration: underline; }
  }
}

.register-link {
  text-align: center;
  margin-top: 20px;
  font-size: 14px;
  color: var(--el-text-color-secondary);

  a {
    color: var(--el-color-primary);
    font-weight: 500;
    text-decoration: none;

    &:hover { text-decoration: underline; }
  }
}
</style>
