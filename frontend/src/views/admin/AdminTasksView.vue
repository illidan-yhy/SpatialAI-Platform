<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import * as adminTasksApi from '@/api/adminTasks'
import { formatDateTime } from '@/utils/status'
import type { AdminTaskResponse, TaskStatus } from '@/types/api'

const tasks = ref<AdminTaskResponse[]>([])
const loading = ref(false)
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const statusFilter = ref<TaskStatus | ''>('')
const userIdFilter = ref<number | undefined>()

async function loadTasks(targetPage = page.value) {
  loading.value = true
  try {
    const data = await adminTasksApi.getTasks({
      page: targetPage,
      page_size: pageSize.value,
      status: statusFilter.value || undefined,
      user_id: userIdFilter.value,
    })
    tasks.value = data.items
    total.value = data.total
    page.value = data.page
    pageSize.value = data.page_size
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '获取全部用户任务失败')
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  statusFilter.value = ''
  userIdFilter.value = undefined
  void loadTasks(1)
}

onMounted(() => loadTasks(1))
</script>

<template>
  <div class="page-container">
    <PageHeader title="任务监控" description="查看所有用户的空间组学任务执行状态" />

    <div class="table-container">
      <div class="table-toolbar">
        <div class="table-toolbar__left">
          <el-input-number v-model="userIdFilter" :min="1" :controls="false" placeholder="用户 ID" style="width: 120px" />
          <el-select v-model="statusFilter" clearable placeholder="任务状态" style="width: 140px" @change="loadTasks(1)">
            <el-option label="排队中" value="queued" />
            <el-option label="处理中" value="running" />
            <el-option label="已完成" value="succeeded" />
            <el-option label="失败" value="failed" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
          <el-button type="primary" @click="loadTasks(1)">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </div>
      </div>

      <el-table v-loading="loading" :data="tasks" stripe row-key="task_id" empty-text="暂无任务记录" style="width: 100%">
        <el-table-column type="expand">
          <template #default="{ row }">
            <div class="task-detail">
              <el-descriptions :column="2" border size="small">
                <el-descriptions-item label="任务编号">{{ row.task_id }}</el-descriptions-item>
                <el-descriptions-item label="上传编号">{{ row.upload_id }}</el-descriptions-item>
                <el-descriptions-item label="任务类型">{{ row.task_type }}</el-descriptions-item>
                <el-descriptions-item label="Worker">{{ row.worker_id || '--' }}</el-descriptions-item>
                <el-descriptions-item label="执行次数">{{ row.attempt_count }}</el-descriptions-item>
                <el-descriptions-item label="开始时间">{{ formatDateTime(row.started_at) }}</el-descriptions-item>
                <el-descriptions-item label="完成时间">{{ formatDateTime(row.finished_at) }}</el-descriptions-item>
                <el-descriptions-item label="阶段信息">{{ row.stage_message || row.stage }}</el-descriptions-item>
                <el-descriptions-item v-if="row.error_message" label="错误信息" :span="2">{{ row.error_message }}</el-descriptions-item>
              </el-descriptions>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="所属用户" width="140">
          <template #default="{ row }"><div>{{ row.username }}</div><div class="owner-id">ID: {{ row.user_id }}</div></template>
        </el-table-column>
        <el-table-column label="上传文件" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">{{ row.original_filename || row.upload_id }}</template>
        </el-table-column>
        <el-table-column label="当前阶段" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">{{ row.stage_message || row.stage }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }"><StatusTag :status="row.status" /></template>
        </el-table-column>
        <el-table-column label="进度" width="150">
          <template #default="{ row }">
            <el-progress :percentage="row.progress" :status="row.status === 'failed' ? 'exception' : row.status === 'succeeded' ? 'success' : undefined" :stroke-width="8" />
          </template>
        </el-table-column>
        <el-table-column label="Worker" width="130" show-overflow-tooltip>
          <template #default="{ row }">{{ row.worker_id || '--' }}</template>
        </el-table-column>
        <el-table-column label="创建时间" width="190">
          <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <el-pagination :total="total" :page-size="pageSize" :current-page="page" layout="total, prev, pager, next" small @current-change="loadTasks" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.table-toolbar { margin-bottom: 16px; }
.table-toolbar__left { display: flex; flex-wrap: wrap; gap: 8px; }
.table-footer { display: flex; justify-content: flex-end; margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--app-border-light); }
.task-detail { padding: 12px 48px; }
.owner-id { margin-top: 2px; color: var(--app-text-tertiary); font-size: 12px; }
</style>
