<script setup lang="ts">
import { computed } from 'vue'
import { useTasksStore } from '@/stores/tasks'
import StatusTag from '@/components/common/StatusTag.vue'
import { formatDateTime } from '@/utils/status'

const store = useTasksStore()
const task = computed(() => store.selectedTask)
</script>

<template>
  <el-drawer
    :model-value="store.detailVisible"
    title="任务详情"
    size="480px"
    @close="store.closeDetail"
  >
    <template v-if="task">
      <div class="detail-section">
        <div class="detail-row">
          <span class="detail-label">任务编号</span>
          <span class="detail-value">{{ task.task_id }}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">上传文件</span>
          <span class="detail-value">{{ task.original_filename || task.upload_id }}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">任务类型</span>
          <span class="detail-value">{{ task.task_type }}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">模型名称</span>
          <span class="detail-value">{{ task.model_name || '默认模型' }}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">当前状态</span>
          <StatusTag :status="task.status" />
        </div>
        <div class="detail-row">
          <span class="detail-label">处理进度</span>
          <el-progress
            :percentage="task.progress"
            :status="task.status === 'failed' ? 'exception' : task.status === 'succeeded' ? 'success' : undefined"
            :stroke-width="12"
            :text-inside="true"
          />
        </div>
        <div class="detail-row">
          <span class="detail-label">当前阶段</span>
          <span class="detail-value">{{ task.stage_message || task.stage }}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">Worker</span>
          <span class="detail-value">{{ task.worker_id || '未分配' }}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">执行次数</span>
          <span class="detail-value">{{ task.attempt_count }}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">创建时间</span>
          <span class="detail-value">{{ formatDateTime(task.created_at) }}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">开始时间</span>
          <span class="detail-value">{{ formatDateTime(task.started_at) }}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">完成时间</span>
          <span class="detail-value">{{ formatDateTime(task.finished_at) }}</span>
        </div>
      </div>

      <div v-if="task.parameters && Object.keys(task.parameters).length > 0" class="detail-section">
        <h4 class="detail-section__title">推理参数</h4>
        <div class="param-list">
          <div
            v-for="(val, key) in task.parameters"
            :key="key"
            class="param-item"
          >
            <span class="param-key">{{ key }}</span>
            <span class="param-value">{{ typeof val === 'object' ? JSON.stringify(val) : String(val) }}</span>
          </div>
        </div>
      </div>

      <div v-if="task.error_message" class="detail-section">
        <el-alert :title="task.error_message" type="error" :closable="false" show-icon />
      </div>
    </template>
  </el-drawer>
</template>

<style scoped>
.detail-section {
  margin-bottom: 24px;
}

.detail-section__title {
  font-size: 14px;
  font-weight: 600;
  color: var(--app-text-primary);
  margin-bottom: 12px;
}

.detail-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid var(--app-border-light);
}

.detail-label {
  font-size: 13px;
  color: var(--app-text-secondary);
}

.detail-value {
  font-size: 13px;
  color: var(--app-text-primary);
  font-weight: 500;
  text-align: right;
}

.param-list {
  background: #f9fafb;
  border-radius: var(--app-radius);
  padding: 12px;
}

.param-item {
  display: flex;
  gap: 12px;
  padding: 6px 0;
  font-size: 13px;
}

.param-key {
  color: var(--app-text-tertiary);
  flex-shrink: 0;
  min-width: 80px;
}

.param-value {
  color: var(--app-text-primary);
  word-break: break-all;
}
</style>
