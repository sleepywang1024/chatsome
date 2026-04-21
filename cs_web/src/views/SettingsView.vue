<template>
  <div class="settings-view">
    <div class="settings-header">
      <h2 class="page-title">个人设置</h2>
      <p class="page-subtitle">管理您的个人信息和账户设置</p>
    </div>
    
    <div class="settings-content" v-loading="loading">
      <el-form :model="userInfoForm" label-width="100px" class="settings-form">
        <el-form-item label="用户名">
          <el-input v-model="userInfoForm.username" disabled />
          <span class="form-tip">用户名不可修改</span>
        </el-form-item>
        
        <el-form-item label="邮箱">
          <el-input 
            v-model="userInfoForm.email" 
            placeholder="请输入邮箱地址"
            clearable
          />
        </el-form-item>
        
        <el-form-item label="手机号">
          <el-input 
            v-model="userInfoForm.phone" 
            placeholder="请输入手机号码"
            clearable
          />
        </el-form-item>
        
        <el-form-item label="密码">
          <div class="password-field">
            <span class="password-mask">••••••••</span>
            <el-button 
              link 
              type="primary" 
              @click="showChangePasswordDialog = true"
            >
              修改密码
            </el-button>
          </div>
        </el-form-item>
        
        <el-form-item class="form-actions">
          <el-button type="primary" @click="saveSettings" :loading="saving">
            保存修改
          </el-button>
          <el-button type="danger" plain @click="handleLogout">
            退出登录
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 修改密码弹窗 -->
    <el-dialog 
      v-model="showChangePasswordDialog" 
      title="修改密码" 
      width="450px"
      :close-on-click-modal="false"
    >
      <el-form :model="passwordForm" label-width="90px" class="password-form">
        <el-alert
          title="为了账户安全，请定期更换密码"
          type="info"
          :closable="false"
          show-icon
          style="margin-bottom: 20px;"
        />
        
        <el-form-item label="当前密码" required>
          <el-input 
            v-model="passwordForm.oldPassword" 
            type="password" 
            placeholder="请输入当前密码"
            show-password
          />
        </el-form-item>
        
        <el-form-item label="新密码" required>
          <el-input 
            v-model="passwordForm.newPassword" 
            type="password" 
            placeholder="请输入新密码（至少6位）"
            show-password
          />
        </el-form-item>
        
        <el-form-item label="确认密码" required>
          <el-input 
            v-model="passwordForm.confirmPassword" 
            type="password" 
            placeholder="请再次输入新密码"
            show-password
            @keyup.enter="handleChangePassword"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="showChangePasswordDialog = false">取消</el-button>
          <el-button type="primary" @click="handleChangePassword" :loading="changingPassword">
            确定修改
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getUserInfo } from '@/api/chat'

const router = useRouter()

// State
const loading = ref(false)
const saving = ref(false)
const changingPassword = ref(false)
const showChangePasswordDialog = ref(false)

const userInfoForm = reactive({
  username: '',
  email: '',
  phone: ''
})

const passwordForm = reactive({
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})

// Methods
async function loadUserInfo() {
  loading.value = true
  try {
    const res = await getUserInfo()
    if (res && res.data) {
      userInfoForm.username = res.data.username
      userInfoForm.email = res.data.email || ''
      userInfoForm.phone = res.data.phone || ''
    }
  } catch {
    ElMessage.error('加载用户信息失败')
  } finally {
    loading.value = false
  }
}

async function saveSettings() {
  // TODO: 调用更新用户信息 API
  saving.value = true
  try {
    // await updateUserInfo({ 
    //   email: userInfoForm.email, 
    //   phone: userInfoForm.phone 
    // })
    
    // 模拟延迟
    await new Promise(resolve => setTimeout(resolve, 500))
    
    ElMessage.success('保存成功')
  } catch {
    ElMessage.error('保存失败，请重试')
  } finally {
    saving.value = false
  }
}

async function handleChangePassword() {
  if (!passwordForm.oldPassword) {
    ElMessage.warning('请输入当前密码')
    return
  }
  
  if (!passwordForm.newPassword || passwordForm.newPassword.length < 6) {
    ElMessage.warning('新密码长度不能少于6位')
    return
  }
  
  if (passwordForm.newPassword !== passwordForm.confirmPassword) {
    ElMessage.error('两次输入的密码不一致')
    return
  }

  changingPassword.value = true
  try {
    // TODO: 调用修改密码 API
    // await changePassword(passwordForm.oldPassword, passwordForm.newPassword)
    
    // 模拟延迟
    await new Promise(resolve => setTimeout(resolve, 800))
    
    ElMessage.success('密码修改成功，请重新登录')
    showChangePasswordDialog.value = false
    
    // 清空表单
    passwordForm.oldPassword = ''
    passwordForm.newPassword = ''
    passwordForm.confirmPassword = ''
    
    // 退出登录
    setTimeout(() => {
      localStorage.removeItem('access_token')
      router.push('/auth')
    }, 1000)
  } catch {
    ElMessage.error('密码修改失败，请重试')
  } finally {
    changingPassword.value = false
  }
}

function handleLogout() {
  ElMessageBox.confirm('确定要退出登录吗?', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    localStorage.removeItem('access_token')
    ElMessage.success('已退出登录')
    router.push('/auth')
  }).catch(() => {})
}

onMounted(() => {
  loadUserInfo()
})
</script>

<style scoped>
.settings-view {
  height: 100%;
  display: flex;
  flex-direction: column;
  background-color: #f5f7fa;
}

.settings-header {
  padding: 24px 32px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
}

.page-title {
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.page-subtitle {
  margin: 0;
  font-size: 14px;
  color: #909399;
}

.settings-content {
  flex: 1;
  padding: 32px;
  overflow-y: auto;
}

.settings-form {
  max-width: 600px;
  background: #fff;
  padding: 32px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.form-tip {
  margin-left: 12px;
  font-size: 12px;
  color: #909399;
}

.password-field {
  display: flex;
  align-items: center;
  gap: 16px;
}

.password-mask {
  font-family: monospace;
  font-size: 16px;
  color: #606266;
  letter-spacing: 2px;
}

.form-actions {
  margin-top: 32px;
  padding-top: 24px;
  border-top: 1px solid #e4e7ed;
}

.form-actions .el-button {
  min-width: 120px;
}

.password-form {
  margin-top: 8px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
</style>