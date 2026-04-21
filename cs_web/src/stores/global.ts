import { ref, computed } from 'vue'
import { defineStore } from 'pinia'

// 用户状态管理
export const useUserStore = defineStore('user', () => {
  // State
  const isLoggedIn = ref<boolean>(false)
  const username = ref<string>('GuestUser')
  const userId = ref<number>(-1)
  const accessToken = ref<string>('')

  // Getters
  const isAuthenticated = computed(() => isLoggedIn.value && !!accessToken.value)

  // Actions
  function login(token: string, name: string, id: number): void {
    isLoggedIn.value = true
    username.value = name
    userId.value = id
    accessToken.value = token
    localStorage.setItem('access_token', token)
  }

  function logout(): void {
    isLoggedIn.value = false
    username.value = 'GuestUser'
    userId.value = -1
    accessToken.value = ''
    localStorage.removeItem('access_token')
  }

  function setUserInfo(name: string, id: number): void {
    username.value = name
    userId.value = id
  }

  // 从 localStorage 恢复登录状态
  function restoreFromStorage(): void {
    const token = localStorage.getItem('access_token')
    if (token) {
      accessToken.value = token
      isLoggedIn.value = true
    }
  }

  return {
    isLoggedIn,
    username,
    userId,
    accessToken,
    isAuthenticated,
    login,
    logout,
    setUserInfo,
    restoreFromStorage
  }
})