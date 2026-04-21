<template>
  <header class="top-nav-bar">
    <div class="nav-left">
      <h1 class="brand-title">ChatSome</h1>
      <span class="brand-slogan">智能对话，无限可能</span>
    </div>

    <div class="nav-right">
      <el-dropdown trigger="click" @command="handleUserCommand">
        <span class="user-profile-trigger">
          <el-avatar :size="32" class="user-avatar">
            {{ isLoggedIn ? username.charAt(0).toUpperCase() : '?' }}
          </el-avatar>
          <span class="username">{{ isLoggedIn ? username : '未登录' }}</span>
          <el-icon class="dropdown-icon"><ArrowDown /></el-icon>
        </span>
        <template #dropdown>
          <el-dropdown-menu>
            <template v-if="isLoggedIn">
              <el-dropdown-item command="profile">
                <el-icon><User /></el-icon>
                个人中心
              </el-dropdown-item>
              <el-dropdown-item command="settings">
                <el-icon><Setting /></el-icon>
                设置
              </el-dropdown-item>
              <el-dropdown-item command="logout" divided>
                <el-icon><SwitchButton /></el-icon>
                退出登录
              </el-dropdown-item>
            </template>
            <template v-else>
              <el-dropdown-item command="login">
                <el-icon><User /></el-icon>
                登录 / 注册
              </el-dropdown-item>
            </template>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </header>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown, User, Setting, SwitchButton } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/global'

const router = useRouter()
const userStore = useUserStore()

// 从 store 中获取状态
const isLoggedIn = computed(() => userStore.isLoggedIn)
const username = computed(() => userStore.username)

function handleUserCommand(command: string): void {
  if (command === 'login') {
    router.push('/auth')
  } else if (command === 'profile') {
    ElMessage.info('个人中心开发中')
  } else if (command === 'settings') {
    router.push('/settings')
  } else if (command === 'logout') {
    ElMessageBox.confirm('确定要退出登录吗?', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }).then(() => {
      userStore.logout()
      ElMessage.success('已退出登录')
      router.push('/auth')
    }).catch(() => { })
  }
}
</script>

<style scoped>
.top-nav-bar {
  height: 60px;
  background: #fff;
  border-bottom: 1px solid #f0f0f0;  /* 使用更浅的边框颜色，弱化边界 */
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  box-shadow: none;  /* 移除阴影，让顶部导航栏与内容区融为一体 */
  position: relative;
  z-index: 100;
}

.nav-left {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.brand-title {
  font-size: 20px;
  font-weight: bold;
  color: #409eff;
  margin: 0;
}

.brand-slogan {
  font-size: 13px;
  color: #909399;
}

.nav-right {
  display: flex;
  align-items: center;
}

.user-profile-trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 20px;
  cursor: pointer;
  transition: background-color 0.2s;
}

.user-profile-trigger:hover {
  background-color: #f5f7fa;
}

.user-avatar {
  background: #409eff;
  color: white;
  font-weight: bold;
}

.username {
  font-size: 14px;
  color: #606266;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dropdown-icon {
  font-size: 12px;
  color: #909399;
}

:deep(.el-dropdown-menu__item) {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
