export type UserStatus = 'enabled' | 'disabled' | 'locked'
export type UserRole = 'admin' | 'user'

export interface UserItem {
  id: string
  username: string
  displayName: string
  role: UserRole
  status: UserStatus
  createdAt: string
}

export interface CreateUserForm {
  username: string
  displayName: string
  role: UserRole
  password: string
  confirmPassword: string
  status: UserStatus
}

export const userStatusLabels: Record<UserStatus, string> = {
  enabled: '启用',
  disabled: '禁用',
  locked: '锁定',
}

export const userStatusColors: Record<UserStatus, string> = {
  enabled: 'success',
  disabled: 'info',
  locked: 'danger',
}

export const userRoleLabels: Record<UserRole, string> = {
  admin: '管理员',
  user: '普通用户',
}
