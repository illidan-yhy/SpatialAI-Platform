import type { UserItem } from '@/types/user'

export const mockUsers: UserItem[] = [
  {
    id: 'U001',
    username: 'admin',
    displayName: '管理员',
    role: 'admin',
    status: 'enabled',
    createdAt: '2026-07-20',
  },
  {
    id: 'U002',
    username: 'user01',
    displayName: '张三',
    role: 'user',
    status: 'enabled',
    createdAt: '2026-07-21',
  },
  {
    id: 'U003',
    username: 'user02',
    displayName: '李四',
    role: 'user',
    status: 'disabled',
    createdAt: '2026-07-21',
  },
  {
    id: 'U004',
    username: 'wangwu',
    displayName: '王五',
    role: 'user',
    status: 'enabled',
    createdAt: '2026-07-19',
  },
  {
    id: 'U005',
    username: 'zhaoliu',
    displayName: '赵六',
    role: 'admin',
    status: 'locked',
    createdAt: '2026-07-18',
  },
]
