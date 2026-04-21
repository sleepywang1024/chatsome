<template>
  <div class="chat-area">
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
        <el-empty description="暂无对话记录，请在下方输入问题开始聊天" />
      </div>

      <!-- 消息列表 -->
      <div v-for="(msg, index) in messages" :key="index" :class="['message-item', msg.role]">
        <!-- 角色标签 -->
        <el-tag :type="msg.role === 'user' ? 'primary' : 'success'" size="small" class="role-tag">
          {{ msg.role === 'user' ? '你' : 'AI' }}
        </el-tag>

        <!-- 消息内容 -->
        <div v-if="msg.role === 'user'" class="message-content user-content">
          {{ msg.content }}
        </div>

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
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import { marked } from 'marked'
import { createChat, getChatMessages, type Chat, type ChatMessage } from '@/api/chat'

// Props
const props = defineProps<{
  activeChatId: number
  userId: number
  chats: Chat[]
}>()

// Emits
const emit = defineEmits<{
  (e: 'update:chats', value: Chat[]): void
  (e: 'update:activeChatId', value: number): void
}>()

// State
interface Message {
  role: 'user' | 'ai'
  content: string
}

const messages = ref<Message[]>([])
const question = ref<string>('')
const loading = ref<boolean>(false)
const historyLoading = ref<boolean>(false)
const messageListRef = ref<HTMLDivElement | null>(null)

// Utils
function renderMarkdown(content: string): string {
  return marked.parse(content) as string
}

function convertHistoryToMessages(history: ChatMessage[]): Message[] {
  return history.map((item) => ({
    role: item.source === 0 ? 'user' : 'ai',
    content: item.content
  }))
}

async function scrollToBottom(): Promise<void> {
  await nextTick()
  if (messageListRef.value) {
    messageListRef.value.scrollTop = messageListRef.value.scrollHeight
  }
}

// Actions
async function loadHistoryForChat(chatId: number): Promise<void> {
  if (chatId === -1) {
    messages.value = []
    return
  }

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

async function handleAskOnStream(): Promise<void> {
  const q = question.value.trim()
  if (!q) return

  let currentChatId = props.activeChatId

  // 如果是新聊天，需要先创建
  if (currentChatId === -1) {
    try {
      const title = q.substring(0, 10) + (q.length > 10 ? '...' : '')
      const res = await createChat(title, props.userId)
      const newChat = res.data

      console.log('New chat created:', newChat)

      const newChats = [newChat, ...props.chats]
      emit('update:chats', newChats)

      currentChatId = newChat.id
      emit('update:activeChatId', currentChatId)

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

  // 预添加 AI 消息占位
  const aiMsgIndex = messages.value.length
  messages.value.push({ role: 'ai', content: '' })

  try {
    const token = localStorage.getItem('access_token')

    const response = await fetch('/api/chat/stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({
        question: q,
        chat_id: currentChatId,
        user_id: props.userId
      })
    })

    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`)
    if (!response.body) throw new Error('Response body is null')

    const reader = response.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let done = false
    let accumulatedContent = ''

    while (!done) {
      const { value, done: readerDone } = await reader.read()
      done = readerDone

      if (value) {
        const chunk = decoder.decode(value, { stream: true })
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.slice(6)
            if (jsonStr === '[DONE]') {
              done = true
              break
            }

            try {
              const data = JSON.parse(jsonStr)
              const contentPiece = data.content || data.delta || data.answer || ''

              if (contentPiece) {
                accumulatedContent += contentPiece
                if (messages.value[aiMsgIndex]) {
                  messages.value[aiMsgIndex].content = accumulatedContent
                }
                await scrollToBottom()
              }
            } catch (e) {
              console.warn('Failed to parse SSE chunk', e)
            }
          }
        }
      }
    }

    // 更新聊天列表顺序
    const activeChatIndex = props.chats.findIndex(c => c.id === currentChatId)
    if (activeChatIndex > 0) {
      const newChats = [...props.chats]
      const activeChat = newChats[activeChatIndex]
      if (activeChat) {
        newChats.splice(activeChatIndex, 1)
        newChats.unshift(activeChat)
        emit('update:chats', newChats)
      }
    }

  } catch (error) {
    console.error('Stream ask error:', error)
    if (messages.value[aiMsgIndex]) {
      messages.value[aiMsgIndex].content = '抱歉，连接中断或发生错误。'
    }
    ElMessage.error('流式请求失败，请检查网络或后端服务')
  } finally {
    loading.value = false
  }
}

function clearMessages(): void {
  messages.value = []
}

// Watch for chat ID changes
watch(
  () => props.activeChatId,
  (newId, oldId) => {
    // 如果是新建聊天（从 -1 变为真实 ID），且当前有未保存的消息，跳过加载历史
    // 因为此时 messages 中已经有最新的对话内容
    if (oldId === -1 && newId !== -1 && messages.value.length > 0) {
      console.log('Skip loading history for newly created chat')
      return
    }

    loadHistoryForChat(newId)
  },
  { immediate: true }
)
</script>

<style scoped>
.chat-area {
  height: 100%;
  display: flex;
  flex-direction: column;
  background-color: #fafafa;
}

.chat-box {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px;
  background: transparent;
}

.message-item {
  display: flex;
  flex-direction: column;
  margin-bottom: 20px;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message-item.user {
  align-items: flex-end;
}

.message-item.ai {
  align-items: flex-start;
}

.role-tag {
  margin-bottom: 8px;
  font-weight: 500;
}

.message-content {
  max-width: 75%;
  padding: 12px 16px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.message-item.user .message-content {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  border-bottom-right-radius: 4px;
}

.message-item.ai .message-content {
  background: #fff;
  border: 1px solid #e4e7ed;
  color: #303133;
  border-bottom-left-radius: 4px;
}

.empty-tip {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.input-area {
  padding: 20px 32px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.input-area .el-input {
  flex: 1;
}

.action-bar {
  padding: 12px 32px;
  background: #fff;
  display: flex;
  justify-content: flex-end;
  border-top: 1px solid #f0f0f0;
}

.loading-tip {
  text-align: center;
  padding: 20px;
  color: #909399;
  font-size: 14px;
}

.loading-tip .el-icon {
  margin-right: 8px;
  vertical-align: middle;
}
</style>
