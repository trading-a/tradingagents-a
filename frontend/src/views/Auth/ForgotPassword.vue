<template>
  <div class="forgot-wrapper">
    <div class="forgot-card-container">
      <div class="forgot-header">
        <img src="/logo.svg" alt="TradingAgents-A" class="logo" />
        <h1 class="title">找回密码</h1>
        <p class="subtitle">通过注册邮箱验证码重置你的登录密码</p>
      </div>

      <el-card class="forgot-card" shadow="always">
        <el-form
          :model="form"
          :rules="rules"
          ref="formRef"
          label-position="top"
          size="large"
        >
          <el-form-item label="注册邮箱" prop="email">
            <el-input
              v-model="form.email"
              placeholder="请输入注册时使用的邮箱"
              prefix-icon="Message"
            >
              <template #append>
                <el-button
                  :disabled="countdown > 0 || sending"
                  :loading="sending"
                  @click="handleSendCode"
                >
                  {{ countdown > 0 ? `${countdown}s 后重发` : '获取验证码' }}
                </el-button>
              </template>
            </el-input>
          </el-form-item>

          <template v-if="codeSent">
            <el-form-item label="验证码" prop="code">
              <el-input
                v-model="form.code"
                placeholder="请输入 6 位邮箱验证码"
                prefix-icon="Key"
                maxlength="6"
              />
            </el-form-item>

            <el-form-item label="新密码" prop="new_password">
              <el-input
                v-model="form.new_password"
                type="password"
                placeholder="请输入新密码（至少 6 位）"
                prefix-icon="Lock"
                show-password
              />
            </el-form-item>

            <el-form-item label="确认新密码" prop="confirm_password">
              <el-input
                v-model="form.confirm_password"
                type="password"
                placeholder="请再次输入新密码"
                prefix-icon="Lock"
                show-password
                @keyup.enter="handleReset"
              />
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                size="large"
                style="width: 100%"
                :loading="resetting"
                @click="handleReset"
              >
                重置密码
              </el-button>
            </el-form-item>
          </template>
        </el-form>
      </el-card>

      <div class="back-link">
        想起密码了？<router-link to="/login">返回登录</router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { authApi } from '@/api/auth'

const router = useRouter()

const formRef = ref<FormInstance>()
const sending = ref(false)
const resetting = ref(false)
const codeSent = ref(false)
const countdown = ref(0)
let timer: ReturnType<typeof setInterval> | null = null

const form = reactive({
  email: '',
  code: '',
  new_password: '',
  confirm_password: ''
})

const validateConfirm = (_rule: unknown, value: string, callback: (error?: Error) => void) => {
  if (value !== form.new_password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules: FormRules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入有效的邮箱地址', trigger: 'blur' }
  ],
  code: [
    { required: true, message: '请输入验证码', trigger: 'blur' },
    { len: 6, message: '验证码为 6 位', trigger: 'blur' }
  ],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于 6 位', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' }
  ]
}

const startCountdown = () => {
  countdown.value = 60
  timer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0 && timer) {
      clearInterval(timer)
      timer = null
    }
  }, 1000)
}

const handleSendCode = async () => {
  try {
    await formRef.value!.validateField('email')
  } catch {
    return
  }
  if (sending.value) return
  try {
    sending.value = true
    await authApi.sendResetCode(form.email)
    codeSent.value = true
    ElMessage.success('验证码已发送至您的邮箱')
    startCountdown()
  } catch (error) {
    const msg = (error as { message?: string })?.message || '验证码发送失败，请重试'
    ElMessage.error(msg)
  } finally {
    sending.value = false
  }
}

const handleReset = async () => {
  try {
    await formRef.value!.validate()
  } catch {
    return
  }
  if (resetting.value) return
  try {
    resetting.value = true
    await authApi.resetPasswordByCode({
      email: form.email,
      code: form.code,
      new_password: form.new_password,
      confirm_password: form.confirm_password
    })
    ElMessage.success('密码重置成功，请使用新密码登录')
    router.push('/login')
  } catch (error) {
    const msg = (error as { message?: string })?.message || '密码重置失败，请重试'
    ElMessage.error(msg)
  } finally {
    resetting.value = false
  }
}

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})
</script>

<style lang="scss" scoped>
.forgot-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: calc(100vh - 64px - 300px);
  padding: 40px 20px;
  background: var(--el-bg-color-page);
}

.forgot-card-container {
  width: 100%;
  max-width: 420px;
}

.forgot-header {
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

.back-link {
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
