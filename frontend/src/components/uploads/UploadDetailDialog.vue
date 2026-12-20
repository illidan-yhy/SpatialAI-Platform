<script setup lang="ts">
import type { UploadResponse } from '@/types/api'
import StatusTag from '@/components/common/StatusTag.vue'
import { formatBytes, formatDateTime } from '@/utils/status'
import { Document } from '@element-plus/icons-vue'

withDefaults(
  defineProps<{
    visible: boolean
    record: UploadResponse | null
    loading?: boolean
    allowDownload?: boolean
  }>(),
  { allowDownload: false },
)

const emit = defineEmits<{
  close: []
  download: [record: UploadResponse]
}>()
</script>

<template>
  <el-dialog :model-value="visible" title="上传文件详情" width="680px" @close="emit('close')">
    <div v-loading="loading">
      <template v-if="record">
        <div class="upload-detail__preview">
          <el-icon :size="32" color="var(--app-primary)"><Document /></el-icon>
          <div><strong>{{ record.original_filename }}</strong><p>{{ record.upload_id }}</p></div>
        </div>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="状态"><StatusTag :status="record.status" /></el-descriptions-item>
          <el-descriptions-item label="文件大小">{{ formatBytes(record.total_size) }}</el-descriptions-item>
          <el-descriptions-item label="文件类型">{{ record.content_type }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatDateTime(record.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="完成时间">{{ formatDateTime(record.completed_at) }}</el-descriptions-item>
          <el-descriptions-item v-if="record.error_message" label="错误信息" :span="2">{{ record.error_message }}</el-descriptions-item>
        </el-descriptions>
      </template>
    </div>
    <template #footer>
      <el-button v-if="allowDownload && record?.status === 'completed'" type="primary" @click="emit('download', record)">下载原文件</el-button>
      <el-button @click="emit('close')">关闭</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.upload-detail__preview { display: flex; align-items: center; gap: 14px; margin-bottom: 18px; }
.upload-detail__preview p { margin: 4px 0 0; color: var(--app-text-tertiary); font-size: 12px; }
</style>
