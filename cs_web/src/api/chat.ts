import http from './http'

// 请求参数类型
interface AskRequest {
  question: string
  chat_id: number
}

// 返回数据类型
interface AskResponse {
  answer: string
}

// 封装问答接口
export function askQuestion(question: string, chat_id: number = 0) {
  return http.post<AskResponse>('/api/ask', {
    question,
    chat_id,
  } as AskRequest)
}

export interface ChatMessage {
  id: number
  chat_id: number
  content: string
  created_at: string
  source: number // 0: 人类  1: AI
}

export function getChatMessages(chatId: number) {
  return http.get<ChatMessage[]>(`/api/chat/${chatId}`)
}

export interface Chat {
  id: number
  user_id: number
  title: string
  status: number // 0: normal  1: deleted
  created_at: string
  updated_at: string
}

export function getChatList(userId: number) {
  return http.get<Chat[]>(`/api/chat/user/${userId}`)
}

export function createChat(title: string, user_id: number) {
  return http.post<Chat>('/api/chat/create', {
    title,
    user_id,
  })
}

export function deleteChat(chat_id: number) {
  return http.post<Chat>(`/api/chat/delete/${chat_id}`, {})
}

export function updateChatTitle(chat_id: number, title: string) {
  return http.post<Chat>(`/api/chat/update/title`, { chat_id, title })
}

export function checkin(username: string, password: string) {
  return http.post(`/api/user/checkin`, {
    username,
    password,
  })
}

export function login(username: string, password: string) {
  const formData = new URLSearchParams()
  formData.append('username', username)
  formData.append('password', password)

  return http.post(`/api/user/login`, formData, {
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded',
    },
  })
}

export function getUserInfo() {
  return http.get(`/api/user/current`, {})
}
