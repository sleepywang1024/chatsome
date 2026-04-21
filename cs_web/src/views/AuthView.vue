<template>
  <div class="auth-container">
    <div class="auth-card">
      <div class="auth-header">
        <h1 class="system-title">ChatSome</h1>
        <p class="system-slogan">智能对话，无限可能</p>
      </div>

      <el-card class="auth-form-card">
        <h2 class="form-title">{{ isRegisterMode ? '用户注册' : '欢迎回来' }}</h2>

        <el-form :model="authForm" label-width="0" class="auth-form">
          <el-form-item>
            <el-input v-model="authForm.username" placeholder="用户名" size="large" prefix-icon="User" />
          </el-form-item>

          <el-form-item>
            <el-input v-model="authForm.password" type="password" placeholder="密码" size="large" prefix-icon="Lock"
              show-password @keyup.enter="handleAuthSubmit" />
          </el-form-item>

          <el-form-item v-if="isRegisterMode">
            <el-input v-model="authForm.confirmPassword" type="password" placeholder="确认密码" size="large"
              prefix-icon="Lock" show-password />
          </el-form-item>

          <el-form-item>
            <el-button type="primary" size="large" class="auth-btn" :loading="loading" @click="handleAuthSubmit">
              {{ isRegisterMode ? '注册' : '登录' }}
            </el-button>
          </el-form-item>
        </el-form>

        <div class="auth-toggle">
          <span>{{ isRegisterMode ? '已有账号？' : '还没有账号？' }}</span>
          <el-link type="primary" @click="toggleAuthMode">
            {{ isRegisterMode ? '立即登录' : '立即注册' }}
          </el-link>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { login, checkin } from '@/api/chat'
import type { AxiosError } from 'axios'

const router = useRouter()

const loading = ref(false)
const isRegisterMode = ref(false)

const authForm = reactive({
  username: '',
  password: '',
  confirmPassword: ''
})

async function handleAuthSubmit(): Promise<void> {
  if (!authForm.username || !authForm.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }

  if (isRegisterMode.value && authForm.password !== authForm.confirmPassword) {
    ElMessage.error('两次输入的密码不一致')
    return
  }

  loading.value = true
  try {
    const res = isRegisterMode.value
      ? await checkin(authForm.username, authForm.password)
      : await login(authForm.username, authForm.password)

    const userInfo = res.data
    localStorage.setItem('access_token', userInfo.access_token)

    ElMessage.success(isRegisterMode.value ? '注册成功' : '登录成功')
    router.push('/chat')
  } catch (error: unknown) {
    console.error('Auth error:', error)
    
    // 提取后端返回的错误信息
    let errorMessage = '操作失败，请重试'
    
    const axiosError = error as AxiosError<{ detail?: string; message?: string }>
    
    if (axiosError.response && axiosError.response.data) {
      // FastAPI HTTPException 返回格式: { detail: "错误信息" }
      errorMessage = axiosError.response.data.detail || axiosError.response.data.message || errorMessage
    } else if (axiosError.message) {
      errorMessage = axiosError.message
    }
    
    ElMessage.error(errorMessage)
  } finally {
    loading.value = false
  }
}

function toggleAuthMode(): void {
  isRegisterMode.value = !isRegisterMode.value
  authForm.password = ''
  authForm.confirmPassword = ''
}
</script>

<style scoped>
.auth-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
}

.auth-card {
  width: 100%;
  max-width: 420px;
}

.auth-header {
  text-align: center;
  margin-bottom: 32px;
  color: white;
}

.system-title {
  font-size: 36px;
  font-weight: bold;
  margin: 0 0 8px 0;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.system-slogan {
  font-size: 16px;
  opacity: 0.9;
  margin: 0;
}

.auth-form-card {
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
}

.form-title {
  text-align: center;
  margin: 0 0 24px 0;
  color: #303133;
  font-size: 24px;
}

.auth-form {
  margin-top: 20px;
}

.auth-btn {
  width: 100%;
  margin-top: 8px;
}

.auth-toggle {
  text-align: center;
  margin-top: 16px;
  color: #606266;
  font-size: 14px;
}

.auth-toggle .el-link {
  margin-left: 8px;
  font-weight: 500;
}
</style>
