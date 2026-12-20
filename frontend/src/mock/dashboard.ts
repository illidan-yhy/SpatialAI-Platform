import type { DashboardStats, TrendItem, RecentTaskItem } from '@/types/dashboard'

export const mockDashboardStats: DashboardStats = {
  todayProcessed: 28,
  runningTasks: 6,
  successRate: '96.4%',
  storageUsed: '326',
  storagePercent: 65,
}

export const mockTrendData: TrendItem[] = [
  { date: '07-15', count: 18 },
  { date: '07-16', count: 24 },
  { date: '07-17', count: 20 },
  { date: '07-18', count: 32 },
  { date: '07-19', count: 28 },
  { date: '07-20', count: 35 },
  { date: '07-21', count: 28 },
]

export const mockRecentTasks: RecentTaskItem[] = [
  { id: 'T10001', fileName: 'image_001.tif', status: 'success', time: '10:22' },
  { id: 'T10002', fileName: 'scan_02.png', status: 'processing', time: '10:18' },
  { id: 'T10003', fileName: 'photo_03.jpg', status: 'failed', time: '09:56' },
  { id: 'T10004', fileName: 'large_file.tif', status: 'pending', time: '09:40' },
  { id: 'T10005', fileName: 'sample.png', status: 'success', time: '09:15' },
]
