import { request } from './request'
import type {
  PageData,
  UploadCompleteResponse,
  UploadResponse,
  UploadChunkResponse,
  UploadStatus,
  WorkflowProgressResponse,
} from '@/types/api'

export interface CreateUploadSessionData {
  original_filename: string
  content_type: string
  total_size: number
  chunk_size?: number | null
  sha256?: string | null
}

export interface UploadListParams {
  page?: number
  page_size?: number
  status?: UploadStatus
}

export function createUploadSession(data: CreateUploadSessionData) {
  return request<UploadResponse>('/uploads', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function getUploads(params: UploadListParams = {}) {
  const query = new URLSearchParams()
  if (params.page !== undefined) query.set('page', String(params.page))
  if (params.page_size !== undefined) query.set('page_size', String(params.page_size))
  if (params.status) query.set('status', params.status)
  const qs = query.toString()
  return request<PageData<UploadResponse>>(`/uploads${qs ? `?${qs}` : ''}`)
}

export function getUpload(uploadId: string) {
  return request<UploadResponse>(`/uploads/${uploadId}`)
}

export function uploadChunk(uploadId: string, chunkIndex: number, blob: Blob, signal?: AbortSignal) {
  const form = new FormData()
  form.append('file', blob)
  return request<UploadChunkResponse>(`/uploads/${uploadId}/chunks/${chunkIndex}`, {
    method: 'PUT',
    body: form,
    signal,
  })
}

export function pauseUpload(uploadId: string) {
  return request<UploadResponse>(`/uploads/${uploadId}/pause`, { method: 'POST' })
}

export function resumeUpload(uploadId: string) {
  return request<UploadResponse>(`/uploads/${uploadId}/resume`, { method: 'POST' })
}

export function completeUpload(uploadId: string) {
  return request<UploadCompleteResponse>(`/uploads/${uploadId}/complete`, { method: 'POST' })
}

export function deleteUpload(uploadId: string) {
  return request<UploadResponse>(`/uploads/${uploadId}`, { method: 'DELETE' })
}

export function renameUpload(uploadId: string, name: string) {
  return request<UploadResponse>(`/uploads/${uploadId}/name`, {
    method: 'PATCH',
    body: JSON.stringify({ name }),
  })
}

export function getWorkflowProgress(uploadId: string) {
  return request<WorkflowProgressResponse>(`/uploads/${uploadId}/workflow-progress`)
}
