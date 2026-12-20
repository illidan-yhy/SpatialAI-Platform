export type TaskStatus = 'pending' | 'uploading' | 'processing' | 'success' | 'failed' | 'cancelled'

export type ProcessType = 'enhance' | 'denoise' | 'detection' | 'analysis' | 'superResolution'

export interface ProcessTask {
  id: string
  fileName: string
  fileSize: string
  type: string
  modelName: string
  status: TaskStatus
  progress: number
  creator: string
  createdAt: string
  duration?: string
  errorMessage?: string
  logs?: TaskLog[]
}

export interface TaskLog {
  time: string
  message: string
}

export const taskStatusLabels: Record<TaskStatus, string> = {
  pending: '等待中',
  uploading: '上传中',
  processing: '处理中',
  success: '已完成',
  failed: '失败',
  cancelled: '已取消',
}

export const taskStatusColors: Record<TaskStatus, string> = {
  pending: 'warning',
  uploading: 'primary',
  processing: 'info',
  success: 'success',
  failed: 'danger',
  cancelled: 'info',
}
