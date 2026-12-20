import { request } from './request'
import type {
  PageData,
  ResultDownloadLinkResponse,
  ResultResponse,
  ResultStatus,
} from '@/types/api'

export interface ResultListParams {
  page?: number
  page_size?: number
  status?: ResultStatus
  task_id?: string
}

export function getResults(params: ResultListParams = {}) {
  const query = new URLSearchParams()
  if (params.page !== undefined) query.set('page', String(params.page))
  if (params.page_size !== undefined) query.set('page_size', String(params.page_size))
  if (params.status) query.set('status', params.status)
  if (params.task_id) query.set('task_id', params.task_id)
  const qs = query.toString()
  return request<PageData<ResultResponse>>(`/results${qs ? `?${qs}` : ''}`)
}

export function getResult(resultId: string) {
  return request<ResultResponse>(`/results/${resultId}`)
}

export function deleteResult(resultId: string) {
  return request<ResultResponse>(`/results/${resultId}`, { method: 'DELETE' })
}

export function getResultDownloadLink(resultId: string) {
  return request<ResultDownloadLinkResponse>(`/results/${resultId}/download-link`, {
    method: 'POST',
  })
}

export async function downloadResultInBrowser(resultId: string) {
  const data = await getResultDownloadLink(resultId)
  const link = document.createElement('a')
  link.href = data.download_url
  link.rel = 'noopener noreferrer'
  document.body.appendChild(link)
  link.click()
  link.remove()
}
