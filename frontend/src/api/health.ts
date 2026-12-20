import type { HealthResponse } from '@/types/api'

export async function getHealth(): Promise<HealthResponse> {
  const response = await fetch('/health')
  if (!response.ok) throw new Error('后端服务不可用')
  return response.json() as Promise<HealthResponse>
}
