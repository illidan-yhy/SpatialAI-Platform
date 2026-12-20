import { ref } from 'vue'
import { defineStore } from 'pinia'
import * as usersApi from '@/api/users'
import type { UserResponse } from '@/types/api'

export const useUsersStore = defineStore('users', () => {
  const users = ref<UserResponse[]>([])
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(20)
  const loading = ref(false)

  async function fetchUsers(params: usersApi.UserListParams = {}) {
    loading.value = true
    try {
      const data = await usersApi.getUsers({
        page: params.page ?? page.value,
        page_size: params.page_size ?? pageSize.value,
        keyword: params.keyword,
        is_active: params.is_active,
        is_admin: params.is_admin,
      })
      users.value = data.items
      total.value = data.total
      page.value = data.page
      pageSize.value = data.page_size
    } finally {
      loading.value = false
    }
  }

  async function createUser(data: usersApi.CreateUserData) {
    await usersApi.createUser(data)
    await fetchUsers()
  }

  async function updateUser(userId: number, data: usersApi.UpdateUserData) {
    await usersApi.updateUser(userId, data)
    await fetchUsers()
  }

  async function toggleActive(user: UserResponse) {
    if (user.is_active) {
      await usersApi.deactivateUser(user.id)
    } else {
      await usersApi.activateUser(user.id)
    }
    await fetchUsers()
  }

  async function toggleAdmin(user: UserResponse) {
    if (user.is_admin) {
      await usersApi.revokeAdmin(user.id)
    } else {
      await usersApi.grantAdmin(user.id)
    }
    await fetchUsers()
  }

  return {
    users,
    total,
    page,
    pageSize,
    loading,
    fetchUsers,
    createUser,
    updateUser,
    toggleActive,
    toggleAdmin,
  }
})
