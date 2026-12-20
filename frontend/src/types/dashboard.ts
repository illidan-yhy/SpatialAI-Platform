export interface DashboardStats {
  todayProcessed: number
  runningTasks: number
  successRate: string
  storageUsed: string
  storagePercent: number
}

export interface TrendItem {
  date: string
  count: number
}

export interface RecentTaskItem {
  id: string
  fileName: string
  status: string
  time: string
}
