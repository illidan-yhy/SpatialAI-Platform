import { request } from './request'
import type { AdminTaskResponse, PageData, TaskStatus } from '@/types/api'

export interface AdminTaskListParams {
  page?: number
  page_size?: number
  status?: TaskStatus
  user_id?: number
}

export function getTasks(params: AdminTaskListParams = {}) {
  const query = new URLSearchParams()
  if (params.page !== undefined) query.set('page', String(params.page))
  if (params.page_size !== undefined) query.set('page_size', String(params.page_size))
  if (params.status) query.set('status', params.status)
  if (params.user_id !== undefined) query.set('user_id', String(params.user_id))
  const qs = query.toString()
  return request<PageData<AdminTaskResponse>>(`/admin/tasks${qs ? `?${qs}` : ''}`)
}
