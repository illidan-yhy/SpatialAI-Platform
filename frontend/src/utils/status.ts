export type BackendTaskStatus = 'queued' | 'running' | 'succeeded' | 'failed' | 'cancelled'
export type BackendUploadStatus = 'created' | 'uploading' | 'paused' | 'completed' | 'failed' | 'deleted'
export type BackendResultStatus = 'generated' | 'deleted'

export const taskStatusLabels: Record<BackendTaskStatus, string> = {
  queued: '排队中',
  running: '处理中',
  succeeded: '已完成',
  failed: '失败',
  cancelled: '已取消',
}

export const taskStatusColors: Record<BackendTaskStatus, string> = {
  queued: 'warning',
  running: 'primary',
  succeeded: 'success',
  failed: 'danger',
  cancelled: 'info',
}

export const uploadStatusLabels: Record<BackendUploadStatus, string> = {
  created: '待上传',
  uploading: '上传中',
  paused: '已暂停',
  completed: '已完成',
  failed: '失败',
  deleted: '已删除',
}

export const uploadStatusColors: Record<BackendUploadStatus, string> = {
  created: 'info',
  uploading: 'primary',
  paused: 'warning',
  completed: 'success',
  failed: 'danger',
  deleted: 'info',
}

export const resultStatusLabels: Record<BackendResultStatus, string> = {
  generated: '已生成',
  deleted: '已删除',
}

export const resultStatusColors: Record<BackendResultStatus, string> = {
  generated: 'success',
  deleted: 'info',
}

export function formatBytes(bytes: number): string {
  if (bytes <= 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1)
  const value = bytes / Math.pow(1024, i)
  return `${value.toFixed(value >= 100 ? 0 : 1)} ${units[i]}`
}

/** 保留服务端的日历时间，只格式化显示精度，不进行隐式时区转换。 */
export function formatDateTime(value: string | null | undefined): string {
  if (!value?.trim()) return '--'
  const input = value.trim()
  const matched = input.match(/^(?:(\d{4}-\d{2}-\d{2})[T ])?([01]\d|2[0-3]):([0-5]\d)(?::([0-5]\d)(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?$/i)
  if (!matched) return /^\d{4}-\d{2}-\d{2}$/.test(input) ? input : '--'
  const date = matched[1] ? `${matched[1]} ` : ''
  return `${date}${matched[2]}:${matched[3]}:${matched[4] ?? '00'}`
}
