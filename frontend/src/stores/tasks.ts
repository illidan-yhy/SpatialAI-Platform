import { ref } from 'vue'
import { defineStore } from 'pinia'
import * as tasksApi from '@/api/tasks'
import type { TaskResponse, TaskStatus } from '@/types/api'

export const useTasksStore = defineStore('tasks', () => {
  const tasks = ref<TaskResponse[]>([])
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(20)
  const loading = ref(false)
  const selectedTask = ref<TaskResponse | null>(null)
  const detailVisible = ref(false)

  async function fetchTasks(params: { page?: number; status?: TaskStatus; upload_id?: string } = {}) {
    loading.value = true
    try {
      const data = await tasksApi.getTasks({
        page: params.page ?? page.value,
        page_size: pageSize.value,
        status: params.status,
        upload_id: params.upload_id,
      })
      tasks.value = data.items
      total.value = data.total
      page.value = data.page
      pageSize.value = data.page_size
    } finally {
      loading.value = false
    }
  }

  async function openDetail(task: TaskResponse) {
    selectedTask.value = task
    detailVisible.value = true
    // 拉取最新任务详情
    try {
      selectedTask.value = await tasksApi.getTask(task.task_id)
    } catch {
      // 保持当前行数据
    }
  }

  function closeDetail() {
    detailVisible.value = false
    selectedTask.value = null
  }

  async function cancelTask(taskId: string) {
    await tasksApi.cancelTask(taskId)
    await fetchTasks()
  }

  return {
    tasks,
    total,
    page,
    pageSize,
    loading,
    selectedTask,
    detailVisible,
    fetchTasks,
    openDetail,
    closeDetail,
    cancelTask,
  }
})
