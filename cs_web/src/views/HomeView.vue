<template>
  <div class="home-container">
    <!-- 左侧侧边栏 -->
    <aside :class="['sidebar', { collapsed: isSidebarCollapsed }]">
      <div class="sidebar-header">
        <el-button v-if="!isSidebarCollapsed" type="primary" @click="createNewChat" icon="Plus" circle title="新建聊天" />
        <el-button text @click="toggleSidebar" :icon="isSidebarCollapsed ? 'Expand' : 'Fold'" title="收起/展开侧边栏" />
      </div>

      <div class="chat-list" v-if="!isSidebarCollapsed">
        <div v-for="chat in chats" :key="chat.id" :class="['chat-item', { active: chat.id === activeChatId }]"
          @click="switchChat(chat.id)">
          <span class="chat-title">{{ chat.title }}</span>
          <el-dropdown trigger="click" @command="(cmd: any) => handleChatCommand(cmd, chat.id)">
            <span class="context-btn" @click.stop>...</span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="rename">更名</el-dropdown-item>
                <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </aside>

    <!-- 右侧主内容区域 -->
    <main class="main-content">
      <!-- 顶部导航栏 - 现在完全独立，不需要 props 和事件监听 -->
      <TopNavBar />

      <!-- 路由视图：显示 ChatArea 或 SettingsView -->
      <div class="content-area">
        <router-view v-slot="{ Component }" :activeChatId="activeChatId" :userId="userStore.userId" :chats="chats"
          @update:chats="chats = $event" @update:activeChatId="activeChatId = $event">

          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>

        </router-view>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import TopNavBar from '@/components/TopNavBar.vue'
import { getChatList, deleteChat, updateChatTitle, type Chat, getUserInfo } from '@/api/chat'
import { useUserStore } from '@/stores/global'

const router = useRouter()
const userStore = useUserStore()

// State
const chats = ref<Chat[]>([])
const activeChatId = ref<number>(-1)
const isSidebarCollapsed = ref<boolean>(false)

// Actions
function toggleSidebar(): void {
  isSidebarCollapsed.value = !isSidebarCollapsed.value
}

function createNewChat(): void {
  activeChatId.value = -1
  if (router.currentRoute.value.path !== '/chat') {
    router.push('/chat')
  }
}

async function switchChat(chatId: number): Promise<void> {
  if (activeChatId.value === chatId) return
  activeChatId.value = chatId
  if (router.currentRoute.value.path !== '/chat') {
    router.push('/chat')
  }
}

function handleChatCommand(command: string, chatId: number): void {
  if (command === 'delete') {
    ElMessageBox.confirm('确定要删除这个对话吗？', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }).then(async () => {
      chats.value = chats.value.filter(c => c.id !== chatId)
      await deleteChat(chatId)
      if (activeChatId.value === chatId) {
        activeChatId.value = -1
      }
    }).catch(() => { })
  } else if (command === 'rename') {
    const chat = chats.value.find(c => c.id === chatId)
    if (chat) {
      ElMessageBox.prompt('请输入新的对话名称', '重命名', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        inputValue: chat.title
      }).then(async ({ value }) => {
        if (value) {
          chat.title = value
          await updateChatTitle(chatId, value)
          ElMessage.success('重命名成功')
        }
      }).catch(() => { })
    }
  }
}

onMounted(async () => {
  // 尝试从 localStorage 恢复登录状态
  userStore.restoreFromStorage()
  
  if (userStore.isLoggedIn) {
    const userInfo = await getUserInfo()
    if (userInfo) {
      userStore.setUserInfo(userInfo.data.username, userInfo.data.user_id)
      
      const list = await getChatList(userStore.userId)
      chats.value = list.data
      if (chats.value.length > 0 && chats.value[0]) {
        activeChatId.value = chats.value[0].id
      }
    } else {
      // 获取用户信息失败，清除登录状态
      userStore.logout()
      router.push('/auth')
    }
  } else {
    router.push('/auth')
  }
})
</script>

<style scoped>
.home-container {
  display: flex;
  height: 100vh;
  width: 100%;
  overflow: hidden;
}

.sidebar {
  width: 260px;
  background-color: #fafafa;  /* 改为与主内容区相同的浅灰色，减少视觉对比 */
  border-right: 1px solid #e8e8e8;  /* 使用更柔和的边框颜色 */
  display: flex;
  flex-direction: column;
  transition: width 0.3s ease;
  flex-shrink: 0;
  z-index: 10;
}

.sidebar.collapsed {
  width: 60px;
}

.sidebar-header {
  height: 60px;  /* 与 TopNavBar 高度保持一致 */
  padding: 0 16px;  /* 调整内边距，垂直方向不再需要 padding */
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #e4e7ed;
  box-sizing: border-box;  /* 确保高度包含 padding */
}

.chat-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.chat-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  margin-bottom: 4px;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.2s;
  color: #606266;
}

.chat-item:hover {
  background-color: #e9ecef;
}

.chat-item.active {
  background-color: #d9ecff;
  color: #409eff;
}

.chat-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
}

.context-btn {
  font-size: 16px;
  color: #909399;
  padding: 0 4px;
  cursor: pointer;
}

.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.content-area {
  flex: 1;
  overflow: hidden;
  position: relative;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
