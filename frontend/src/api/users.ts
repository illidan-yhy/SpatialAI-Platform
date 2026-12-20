import { request } from './request'
import type { PageData, UserResponse } from '@/types/api'

export interface UserListParams {
  page?: number
  page_size?: number
  keyword?: string
  is_active?: boolean
  is_admin?: boolean
}

export interface CreateUserData {
  username: string
  password: string
  nickname?: string | null
  email?: string | null
  avatar?: string | null
  is_active?: boolean
  is_admin?: boolean
}

export interface UpdateUserData {
  nickname?: string | null
  email?: string | null
  avatar?: string | null
  is_active?: boolean
  is_admin?: boolean
}

export function getUsers(params: UserListParams = {}) {
  const query = new URLSearchParams()
  if (params.page !== undefined) query.set('page', String(params.page))
  if (params.page_size !== undefined) query.set('page_size', String(params.page_size))
  if (params.keyword) query.set('keyword', params.keyword)
  if (params.is_active !== undefined) query.set('is_active', String(params.is_active))
  if (params.is_admin !== undefined) query.set('is_admin', String(params.is_admin))
  const qs = query.toString()
  return request<PageData<UserResponse>>(`/admin/users${qs ? `?${qs}` : ''}`)
}

export function createUser(data: CreateUserData) {
  return request<UserResponse>('/admin/users', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function getUser(userId: number) {
  return request<UserResponse>(`/admin/users/${userId}`)
}

export function updateUser(userId: number, data: UpdateUserData) {
  return request<UserResponse>(`/admin/users/${userId}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  })
}

export function activateUser(userId: number) {
  return request<UserResponse>(`/admin/users/${userId}/activate`, { method: 'POST' })
}

export function deactivateUser(userId: number) {
  return request<UserResponse>(`/admin/users/${userId}/deactivate`, { method: 'POST' })
}

export function grantAdmin(userId: number) {
  return request<UserResponse>(`/admin/users/${userId}/grant-admin`, { method: 'POST' })
}

export function revokeAdmin(userId: number) {
  return request<UserResponse>(`/admin/users/${userId}/revoke-admin`, { method: 'POST' })
}

export function resetUserPassword(userId: number, password: string) {
  return request<UserResponse>(`/admin/users/${userId}/reset-password`, {
    method: 'POST',
    body: JSON.stringify({ password }),
  })
}

export function changeOwnPassword(currentPassword: string, newPassword: string) {
  return request<UserResponse>('/admin/users/me/change-password', {
    method: 'POST',
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  })
}
