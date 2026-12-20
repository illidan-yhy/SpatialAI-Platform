export interface ModelService {
  id: string
  name: string
  type: string
  version: string
  status: 'online' | 'offline' | 'maintenance'
  apiUrl: string
  gpuUsage: number
  memoryUsed: string
  memoryTotal: string
  queueTasks: number
  description: string
  capabilities: ModelCapability[]
}

export interface ModelCapability {
  name: string
  status: 'available' | 'comingSoon'
}
