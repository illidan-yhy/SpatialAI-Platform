import { downloadFile, request } from './request'
import type { AdminUploadResponse, PageData, UploadStatus } from '@/types/api'

export interface AdminUploadListParams {
  page?: number
  page_size?: number
  status?: UploadStatus
  user_id?: number
  keyword?: string
}

export function getUploads(params: AdminUploadListParams = {}) {
  const query = new URLSearchParams()
  if (params.page !== undefined) query.set('page', String(params.page))
  if (params.page_size !== undefined) query.set('page_size', String(params.page_size))
  if (params.status) query.set('status', params.status)
  if (params.user_id !== undefined) query.set('user_id', String(params.user_id))
  if (params.keyword) query.set('keyword', params.keyword)
  const qs = query.toString()
  return request<PageData<AdminUploadResponse>>(`/admin/uploads${qs ? `?${qs}` : ''}`)
}

export function deleteUpload(uploadId: string) {
  return request<AdminUploadResponse>(`/admin/uploads/${uploadId}`, { method: 'DELETE' })
}

export function downloadUpload(uploadId: string, filename?: string) {
  return downloadFile(`/admin/uploads/${uploadId}/download`, filename)
}
