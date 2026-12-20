import type { ApiResponse } from '@/types/api'
import { formatApiDetail } from '@/utils/apiError'

export const API_BASE_URL = '/api/v1'

export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

function getToken(): string | null {
  return localStorage.getItem('access_token')
}

export function setToken(token: string | null) {
  if (token) {
    localStorage.setItem('access_token', token)
  } else {
    localStorage.removeItem('access_token')
  }
}

export function handleUnauthorized() {
  setToken(null)
  if (window.location.pathname !== '/login') {
    window.location.href = '/login'
  }
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken()
  const headers = new Headers(options.headers)

  if (!(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  })

  const contentType = response.headers.get('content-type') || ''
  let body: ApiResponse<T> | null = null

  if (contentType.includes('application/json')) {
    body = (await response.json()) as ApiResponse<T>
  }

  if (!response.ok) {
    const detail =
      body && 'detail' in body
        ? formatApiDetail((body as unknown as { detail: unknown }).detail)
        : null
    if (response.status === 401) {
      handleUnauthorized()
    }
    throw new ApiError(detail || response.statusText, response.status)
  }

  if (body && typeof body.code === 'number' && body.code !== 200) {
    if (body.code === 401) {
      handleUnauthorized()
    }
    throw new ApiError(body.message || '请求失败', body.code)
  }

  return body?.data as T
}

export async function downloadFile(path: string, filename?: string) {
  const token = getToken()
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })

  if (!response.ok) {
    throw new ApiError('下载失败', response.status)
  }

  const blob = await response.blob()
  const responseFilename = parseContentDispositionFilename(
    response.headers.get('content-disposition'),
  )
  const downloadFilename = resolveDownloadFilename(filename, responseFilename)
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = downloadFilename
  a.click()
  URL.revokeObjectURL(url)
}

function parseContentDispositionFilename(header: string | null): string | undefined {
  if (!header) return undefined

  const encoded = header.match(/filename\*\s*=\s*(?:UTF-8'')?([^;]+)/i)?.[1]
  if (encoded) {
    const value = encoded.trim().replace(/^"|"$/g, '')
    try {
      return decodeURIComponent(value)
    } catch {
      return value
    }
  }

  return header.match(/filename\s*=\s*"([^"]+)"/i)?.[1]
    ?? header.match(/filename\s*=\s*([^;]+)/i)?.[1]?.trim()
}

function getFileExtension(filename: string): string {
  const basename = filename.split(/[\\/]/).pop() || ''
  const dotIndex = basename.lastIndexOf('.')
  return dotIndex > 0 ? basename.slice(dotIndex) : ''
}

function resolveDownloadFilename(
  requestedFilename?: string,
  responseFilename?: string,
): string {
  const requested = requestedFilename?.trim()
  if (!requested) return responseFilename || 'download'
  if (getFileExtension(requested)) return requested

  const responseExtension = responseFilename ? getFileExtension(responseFilename) : ''
  return `${requested}${responseExtension}`
}

export async function requestBlob(path: string): Promise<Blob> {
  const token = getToken()
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })

  if (!response.ok) {
    let message = response.statusText || '文件加载失败'
    const contentType = response.headers.get('content-type') || ''
    if (contentType.includes('application/json')) {
      const body = (await response.json()) as { detail?: string; message?: string }
      message = body.detail || body.message || message
    }
    if (response.status === 401) {
      handleUnauthorized()
    }
    throw new ApiError(message, response.status)
  }

  return response.blob()
}
