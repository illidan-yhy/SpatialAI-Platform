import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import * as authApi from '@/api/auth'
import { setToken } from '@/api/request'
import type { UserResponse } from '@/types/api'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem('access_token'))
  const user = ref<UserResponse | null>(null)

  const isAuthenticated = computed(() => Boolean(token.value))
  const currentUser = computed(() => user.value)
  const isAdmin = computed(() => user.value?.is_admin === true)
  const displayName = computed(() => user.value?.nickname || user.value?.username || '用户')

  async function login(username: string, password: string, captchaId: string, captchaCode: string) {
    const data = await authApi.login(username, password, captchaId, captchaCode)
    setToken(data.access_token)
    token.value = data.access_token

    // 获取当前用户信息
    try {
      user.value = await authApi.getCurrentUser()
    } catch {
      user.value = null
    }
  }

  async function fetchCurrentUser() {
    user.value = await authApi.getCurrentUser()
  }

  function logout() {
    setToken(null)
    token.value = null
    user.value = null
  }

  return {
    token,
    user,
    isAuthenticated,
    currentUser,
    isAdmin,
    displayName,
    login,
    fetchCurrentUser,
    logout,
  }
})
