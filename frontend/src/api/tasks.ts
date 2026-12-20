import { request } from './request'
import type { PageData, ResultResponse, TaskResponse, TaskStatus } from '@/types/api'

export interface TaskListParams {
  page?: number
  page_size?: number
  status?: TaskStatus
  upload_id?: string
}

export interface CreateTaskData {
  upload_id: string
  task_type?: 'spatial_omics_pipeline'
  model_name?: string | null
  parameters: {
    pipeline_name?: 'as_virtual_transcriptomics'
    disease_code?: string
    disease_name?: string
    panel_code?: string
  }
}

export function createTask(data: CreateTaskData) {
  return request<TaskResponse>('/tasks', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function getTasks(params: TaskListParams = {}) {
  const query = new URLSearchParams()
  if (params.page !== undefined) query.set('page', String(params.page))
  if (params.page_size !== undefined) query.set('page_size', String(params.page_size))
  if (params.status) query.set('status', params.status)
  if (params.upload_id) query.set('upload_id', params.upload_id)
  const qs = query.toString()
  return request<PageData<TaskResponse>>(`/tasks${qs ? `?${qs}` : ''}`)
}

export function getTask(taskId: string) {
  return request<TaskResponse>(`/tasks/${taskId}`)
}

export function cancelTask(taskId: string) {
  return request<TaskResponse>(`/tasks/${taskId}/cancel`, { method: 'POST' })
}

export function getTaskResult(taskId: string) {
  return request<ResultResponse>(`/tasks/${taskId}/result`)
}
