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

          <!-- 上下文操作菜单 -->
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

    <!-- 右侧主聊天区域 -->
    <main class="chat-page">
      <h2 class="title">亲，聊点什么~~</h2>

      <!-- 加载历史中的提示 -->
      <div v-if="historyLoading" class="loading-tip">
        <el-icon class="is-loading">
          <Loading />
        </el-icon>
        正在加载历史记录...
      </div>

      <!-- 消息区域 -->
      <div class="chat-box" ref="messageListRef">

        <!-- 空状态 -->
        <div v-if="!historyLoading && messages.length === 0" class="empty-tip">
          <el-empty description="暂无对话记录，请在下方输入问题" />
        </div>

        <!-- 消息列表 -->
        <div v-for="(msg, index) in messages" :key="index" :class="['message-item', msg.role]">
          <!-- 角色标签 -->
          <el-tag :type="msg.role === 'user' ? 'primary' : 'success'" size="small" class="role-tag">
            {{ msg.role === 'user' ? '你' : 'AI' }}
          </el-tag>

          <!-- 消息内容 -->
          <!-- 用户消息：纯文本 -->
          <div v-if="msg.role === 'user'" class="message-content user-content">
            {{ msg.content }}
          </div>

          <!-- AI消息：渲染 Markdown -->
          <div v-else class="message-content ai-content markdown-body" v-html="renderMarkdown(msg.content)" />
        </div>

      </div>

      <!-- 输入区域 -->
      <div class="input-area">
        <el-input v-model="question" placeholder="请输入你的问题..." :disabled="loading || historyLoading"
          @keyup.enter="handleAskOnStream" size="large" clearable type="textarea" :rows="2" resize="none" />
        <el-button type="primary" size="large" :loading="loading" @click="handleAskOnStream"
          :disabled="!question.trim() || historyLoading">
          {{ loading ? '思考中...' : '发送' }}
        </el-button>
      </div>

      <!-- 操作栏 -->
      <div class="action-bar">
        <el-button text type="danger" @click="clearMessages" :disabled="messages.length === 0 || loading">
          清空对话
        </el-button>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref, nextTick, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Loading, Plus, Expand, Fold } from '@element-plus/icons-vue'
import { marked } from 'marked'
import { getChatList, getChatMessages, askQuestion, createChat, deleteChat, updateChatTitle, type Chat, type ChatMessage } from '@/api/chat'

// 消息类型定义
interface Message {
  role: 'user' | 'ai'
  content: string
}

// 聊天列表
const chats = ref<Chat[]>([])

// 消息列表
const messages = ref<Message[]>([])

// 当前输入的问题
const question = ref<string>('')

// 加载状态
const loading = ref<boolean>(false)

// 加载历史记录的加载状态
const historyLoading = ref<boolean>(false)

// 消息列表 DOM 引用
const messageListRef = ref<HTMLDivElement | null>(null)

// 当前激活的聊天 ID
const activeChatId = ref<number>(1)

// 侧边栏折叠状态
const isSidebarCollapsed = ref<boolean>(false)

const user_id = 1 // 模拟用户 ID，实际应用中应从认证系统获取


// ─────────────────────────────────────────
// 工具函数
// ─────────────────────────────────────────

/**
 * 把 Markdown 字符串渲染成 HTML 字符串
 * 用在模板的 v-html 指令上
 */
function renderMarkdown(content: string): string {
  // marked.parse 返回 string | Promise<string>
  // 同步调用时返回 string，这里用类型断言告诉 TypeScript
  return marked.parse(content) as string
}

/**
 * 把后端的 HistoryItem[] 转换成前端的 Message[]
 * source: 0 → role: 'user'
 * source: 1 → role: 'ai'
 */
function convertHistoryToMessages(history: ChatMessage[]): Message[] {
  return history.map((item) => ({
    role: item.source === 0 ? 'user' : 'ai',
    content: item.content
  }))
}

// 自动滚动到底部
async function scrollToBottom(): Promise<void> {
  await nextTick()
  if (messageListRef.value) {
    messageListRef.value.scrollTop = messageListRef.value.scrollHeight
  }
}

/**
 * 切换侧边栏显示/隐藏
 */
function toggleSidebar(): void {
  isSidebarCollapsed.value = !isSidebarCollapsed.value
}

/**
 * 创建新聊天
 */
function createNewChat(): void {
  activeChatId.value = -1 // 设置一个特殊值表示新聊天
  messages.value = [] // 清空消息，准备新对话
}

/**
 * 切换聊天
 */
async function switchChat(chatId: number): Promise<void> {
  if (activeChatId.value === chatId) return

  activeChatId.value = chatId
  messages.value = [] // 清空当前消息
  await loadHistoryForChat(chatId)
}

/**
 * 加载指定聊天的历史记录
 */
async function loadHistoryForChat(chatId: number): Promise<void> {
  historyLoading.value = true
  try {
    const res = await getChatMessages(chatId)
    messages.value = convertHistoryToMessages(res.data)
    await scrollToBottom()
  } catch {
    ElMessage.error('加载历史记录失败')
  } finally {
    historyLoading.value = false
  }
}

/**
 * 处理聊天上下文菜单命令
 */
function handleChatCommand(command: string, chatId: number): void {
  if (command === 'delete') {
    ElMessageBox.confirm('确定要删除这个对话吗？', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }).then(() => {
      if (activeChatId.value === chatId) {
        messages.value = []
        activeChatId.value = -1
      }
      chats.value = chats.value.filter(c => c.id !== chatId)
      deleteChat(chatId)
    }).catch(() => { })

  } else if (command === 'rename') {
    const chat = chats.value.find(c => c.id === chatId)
    if (chat) {
      ElMessageBox.prompt('请输入新的对话名称', '重命名', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        inputValue: chat.title
      }).then(({ value }) => {
        if (value) {
          chat.title = value
          updateChatTitle(chatId, value)
          ElMessage.success('重命名成功')
        }
      }).catch(() => { })
    }
  }
}

/**
 * 组件挂载时自动加载历史记录
 * onMounted 相当于"页面打开时自动执行"
 */
onMounted(async () => {
  const list = await getChatList(user_id)
  chats.value = list.data

  if (chats.value.length > 0) {

    activeChatId.value = (chats.value[0] as Chat).id

    await loadHistoryForChat(activeChatId.value)
  }
})

// 发送问题 (原有非流式版本，保留以防万一，但建议后续统一)
async function handleAsk(): Promise<void> {
  const q = question.value.trim()
  if (!q) return

  if (activeChatId.value === -1) {
    // 如果是新聊天，先创建一个聊天记录
    try {
      const title = q.substring(0, 10) + (q.length > 10 ? '...' : '')
      const res = await createChat(title, user_id)
      const newChat = res.data
      chats.value.unshift(newChat) // 把新聊天放到列表顶部
      activeChatId.value = newChat.id // 切换到新聊天
    } catch (error) {
      console.error('Create chat error:', error)
      ElMessage.error('创建新对话失败，请稍后重试')
      return
    }
  }

  // 添加用户消息
  messages.value.push({ role: 'user', content: q })
  question.value = ''
  loading.value = true


  await scrollToBottom()

  try {
    // 使用 activeChatId 作为 chatId
    const res = await askQuestion(q, activeChatId.value)
    messages.value.push({ role: 'ai', content: res.data.answer })

    //在chats中定位activeChatId.value对应的聊天，并把它移动到列表的开头（顶部）
    const activeChatIndex = chats.value.findIndex(c => c.id === activeChatId.value)
    if (activeChatIndex > 0) {
      const [activeChat] = chats.value.splice(activeChatIndex, 1)
      chats.value.unshift(activeChat)
    }

    await scrollToBottom()
  } catch (error: any) {
    console.error('Ask question error:', error)
    if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
      ElMessage.warning('请求超时，后端处理时间较长，请稍后重试或检查后端配置')
    } else if (error.response) {
      ElMessage.error(`请求失败: ${error.response.status} ${error.response.data?.message || error.response.statusText}`)
    } else {
      // More specific message for network errors vs unknown errors
      if (error.code === 'ERR_NETWORK') {
        ElMessage.error('网络连接失败，请检查网络或后端服务是否启动')
      } else {
        ElMessage.error('请求失败，请检查后端服务是否启动或网络连接')
      }
    }
  } finally {
    loading.value = false
  }


}

/**
 * 流式发送问题 (SSE)
 * 使用 fetch API 处理 Server-Sent Events
 */
async function handleAskOnStream(): Promise<void> {
  const q = question.value.trim()
  if (!q) return

  let currentChatId = activeChatId.value

  // 1. 如果是新聊天，先创建聊天记录
  if (currentChatId === -1) {
    try {
      const title = q.substring(0, 10) + (q.length > 10 ? '...' : '')
      const res = await createChat(title, user_id)
      const newChat = res.data
      chats.value.unshift(newChat)
      currentChatId = newChat.id
      activeChatId.value = newChat.id
    } catch (error) {
      console.error('Create chat error:', error)
      ElMessage.error('创建新对话失败，请稍后重试')
      return
    }
  }

  // 2. 添加用户消息到界面
  messages.value.push({ role: 'user', content: q })
  question.value = ''
  loading.value = true

  // 3. 预添加一个空的 AI 消息，用于后续流式填充
  const aiMessageIndex = messages.value.length
  messages.value.push({ role: 'ai', content: '' })

  await scrollToBottom()

  try {
    // 假设后端流式接口地址，请根据实际情况修改 URL
    // 如果后端接口在同一域名下，可以使用相对路径，例如 '/api/chat/stream'
    // 如果需要携带 Token，请在 headers 中添加
    const response = await fetch('/api/chat/stream', { // <--- 请确认此处的后端流式接口地址
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        // 'Authorization': 'Bearer YOUR_TOKEN' // 如果需要认证
      },
      body: JSON.stringify({
        question: q,
        chat_id: currentChatId,
        user_id: user_id
      })
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    if (!response.body) {
      throw new Error('Response body is null')
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let done = false
    let accumulatedContent = ''

    while (!done) {
      const { value, done: readerDone } = await reader.read()
      done = readerDone

      if (value) {
        const chunk = decoder.decode(value, { stream: true })
        console.debug('Received chunk:', chunk)
        // 解析 SSE 格式数据
        // 通常 SSE 格式为: data: {"content": "..."}\n\n
        // 这里需要根据后端实际返回的格式进行解析
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.slice(6) // 去掉 'data: '
            if (jsonStr === '[DONE]') {
              done = true
              break
            }
            try {
              const data = JSON.parse(jsonStr)
              // 假设后端返回的结构是 { content: '...' } 或者 { delta: '...' }
              // 请根据后端实际返回字段调整
              const contentPiece = data.content || data.delta || data.answer || ''
              if (contentPiece) {
                accumulatedContent += contentPiece
                // 实时更新最后一条 AI 消息
                messages.value[aiMessageIndex].content = accumulatedContent
                await scrollToBottom()
              }
            } catch (e) {
              console.warn('Failed to parse SSE chunk', e)
            }
          }
        }
      }
    }

    // 4. 流式结束后，更新聊天列表顺序（如果有必要）
    const activeChatIndex = chats.value.findIndex(c => c.id === currentChatId)
    if (activeChatIndex > 0) {
      const [activeChat] = chats.value.splice(activeChatIndex, 1)
      chats.value.unshift(activeChat)
    }

  } catch (error: any) {
    console.error('Stream ask error:', error)
    // 如果出错，移除那个空白的 AI 消息或者显示错误
    if (messages.value[aiMessageIndex]?.content === '') {
      messages.value[aiMessageIndex].content = '抱歉，连接中断或发生错误。'
    }

    if (error.message?.includes('timeout')) {
      ElMessage.warning('请求超时')
    } else {
      ElMessage.error('流式请求失败，请检查网络或后端服务')
    }
  } finally {
    loading.value = false
  }
}

// 清空对话
function clearMessages(): void {
  messages.value = []
}
</script>

<style scoped>
.home-container {
  display: flex;
  height: 100vh;
  width: 100%;
  overflow: hidden;
}

/* 侧边栏样式 */
.sidebar {
  width: 260px;
  background-color: #f5f7fa;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  transition: width 0.3s ease;
  flex-shrink: 0;
}

.sidebar.collapsed {
  width: 60px;
}

.sidebar-header {
  padding: 16px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #e4e7ed;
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

.context-btn:hover {
  color: #409eff;
}

/* 主聊天区域样式调整 */
.chat-page {
  flex: 1;
  max-width: none;
  /* 移除之前的最大宽度限制，让它占满剩余空间 */
  margin: 0;
  padding: 20px;
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: #fff;
}

.title {
  font-size: 22px;
  font-weight: bold;
  margin-bottom: 20px;
  color: #303133;
}

.chat-box {
  flex: 1;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #fafafa;
  overflow-y: auto;
  padding: 16px;
  margin-bottom: 16px;
  min-height: 300px;
}

.message-list {
  height: 100%;
  overflow-y: auto;
}

.message-item {
  display: flex;
  flex-direction: column;
  margin-bottom: 16px;
}

.message-item.user {
  align-items: flex-end;
}

.message-item.ai {
  align-items: flex-start;
}

.role-tag {
  margin-bottom: 6px;
}

.message-content {
  max-width: 80%;
  /* 稍微限制一下宽度，美观一些 */
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 14px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-word;
}

.message-item.user .message-content {
  background: #409eff;
  color: #fff;
}

.message-item.ai .message-content {
  background: #fff;
  border: 1px solid #e4e7ed;
  color: #303133;
}

.empty-tip {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.input-area {
  display: flex;
  gap: 12px;
  margin-bottom: 8px;
}

.input-area .el-input {
  flex: 1;
}

.action-bar {
  display: flex;
  justify-content: flex-end;
}
</style>
