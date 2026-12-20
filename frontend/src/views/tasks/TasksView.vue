<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useTasksStore } from '@/stores/tasks'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import TaskDetailDrawer from '@/components/tasks/TaskDetailDrawer.vue'
import { formatDateTime } from '@/utils/status'

const router = useRouter()
const store = useTasksStore()
const filterStatus = ref('')
const uploadIdFilter = ref('')

function handleCreateTask() {
  router.push('/process')
}

async function handleRefresh() {
  await store.fetchTasks({
    status: (filterStatus.value || undefined) as never,
    upload_id: uploadIdFilter.value.trim() || undefined,
    page: 1,
  })
}

async function handleCancelTask(taskId: string) {
  try {
    await store.cancelTask(taskId)
    ElMessage.success('任务已取消')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '取消失败')
  }
}

onMounted(() => {
  store.fetchTasks()
})
</script>

<template>
  <div class="page-container">
    <PageHeader title="任务中心" description="查看上传和 AI 模型处理任务的排队情况" />

    <div class="table-container">
      <div class="table-toolbar">
        <div class="table-toolbar__left">
          <el-select
            v-model="filterStatus"
            placeholder="状态筛选"
            style="width: 140px"
            clearable
            @change="handleRefresh"
          >
            <el-option label="排队中" value="queued" />
            <el-option label="处理中" value="running" />
            <el-option label="已完成" value="succeeded" />
            <el-option label="失败" value="failed" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
          <el-button @click="handleRefresh">刷新</el-button>
          <el-input v-model="uploadIdFilter" clearable placeholder="按 upload_id 筛选" style="width: 220px" @keyup.enter="handleRefresh" @clear="handleRefresh" />
        </div>
        <div class="table-toolbar__right">
          <el-button type="primary" @click="handleCreateTask">新建任务</el-button>
        </div>
      </div>

      <el-table
        :data="store.tasks"
        v-loading="store.loading"
        stripe
        style="width: 100%"
        @row-click="(row: any) => store.openDetail(row)"
      >
        <el-table-column type="index" label="#" width="50" />
        <el-table-column prop="task_id" label="任务编号" width="150" show-overflow-tooltip />
        <el-table-column label="上传文件" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">{{ row.original_filename || row.upload_id }}</template>
        </el-table-column>
        <el-table-column label="当前阶段" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">{{ row.stage_message || row.stage }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <StatusTag :status="row.status" />
          </template>
        </el-table-column>
        <el-table-column label="进度" width="140">
          <template #default="{ row }">
            <el-progress
              :percentage="row.progress"
              :status="row.status === 'failed' ? 'exception' : row.status === 'succeeded' ? 'success' : undefined"
              :stroke-width="8"
            />
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="190">
          <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click.stop="store.openDetail(row)">
              详情
            </el-button>
            <el-button
              v-if="row.status === 'queued'"
              type="danger"
              link
              size="small"
              @click.stop="handleCancelTask(row.task_id)"
            >
              取消
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <el-pagination
          :total="store.total"
          :page-size="store.pageSize"
          :current-page="store.page"
          layout="total, prev, pager, next"
          small
          @current-change="(p: number) => store.fetchTasks({ page: p, status: (filterStatus || undefined) as never, upload_id: uploadIdFilter.trim() || undefined })"
        />
      </div>
    </div>

    <TaskDetailDrawer />
  </div>
</template>

<style scoped>
.table-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.table-toolbar__left {
  display: flex;
  gap: 8px;
}

.table-footer {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--app-border-light);
}
</style>
