export interface HistoryRecord {
  id: string
  taskId: string
  fileName: string
  fileSize: string
  type: string
  modelName: string
  status: string
  creator: string
  createdAt: string
  duration: string
  completedAt: string
  parameters: Record<string, string>
  outputDescription: string
}
