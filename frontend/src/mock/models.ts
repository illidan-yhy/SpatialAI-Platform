import type { ModelService } from '@/types/model'

export const mockModelService: ModelService = {
  id: 'M001',
  name: 'image-process-model-v1',
  type: '图像处理',
  version: 'v1.2.0',
  status: 'online',
  apiUrl: 'http://localhost:8001/v1',
  gpuUsage: 72,
  memoryUsed: '18.6',
  memoryTotal: '24',
  queueTasks: 6,
  description: '基于 vLLM 部署的图像处理模型服务，支持多种图像分析任务。',
  capabilities: [
    { name: '图像增强', status: 'available' },
    { name: '目标检测', status: 'comingSoon' },
    { name: '图像分析', status: 'available' },
  ],
}
