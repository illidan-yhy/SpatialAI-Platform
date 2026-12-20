<script setup lang="ts">
import { computed } from 'vue'
import { ElMessage } from 'element-plus'
import type { ResultResponse } from '@/types/api'
import StatusTag from '@/components/common/StatusTag.vue'
import { Download } from '@element-plus/icons-vue'
import * as resultsApi from '@/api/results'
import { formatBytes, formatDateTime } from '@/utils/status'

const props = defineProps<{
  visible: boolean
  record: ResultResponse | null
  loading?: boolean
}>()

const emit = defineEmits<{ close: [] }>()
const formattedJson = computed(() => props.record?.result_json ? JSON.stringify(props.record.result_json, null, 2) : '无结构化输出')

async function handleDownload() {
  if (!props.record) return
  try {
    await resultsApi.downloadResultInBrowser(props.record.result_id)
    ElMessage.success('下载已开始')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '下载失败')
  }
}
</script>

<template>
  <el-dialog :model-value="visible" title="空间组学结果详情" width="760px" @close="emit('close')">
    <div v-loading="loading">
      <template v-if="record">
        <div class="info-section">
          <h4 class="info-section__title">基础信息</h4>
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="结果名称">{{ record.result_name || record.result_id }}</el-descriptions-item>
            <el-descriptions-item label="任务编号">{{ record.task_id }}</el-descriptions-item>
            <el-descriptions-item label="上传编号">{{ record.upload_id }}</el-descriptions-item>
            <el-descriptions-item label="结果类型">{{ record.result_type }}</el-descriptions-item>
            <el-descriptions-item label="状态"><StatusTag :status="record.status" /></el-descriptions-item>
            <el-descriptions-item label="创建时间">{{ formatDateTime(record.created_at) }}</el-descriptions-item>
            <el-descriptions-item label="产物文件">{{ record.has_artifact ? '可下载' : '无' }}</el-descriptions-item>
            <el-descriptions-item label="文件大小">{{ record.file_size === null ? '--' : formatBytes(record.file_size) }}</el-descriptions-item>
            <el-descriptions-item v-if="record.error_message" label="错误信息" :span="2">{{ record.error_message }}</el-descriptions-item>
          </el-descriptions>
        </div>
        <div class="info-section">
          <h4 class="info-section__title">结构化结果 JSON</h4>
          <pre class="result-json">{{ formattedJson }}</pre>
        </div>
      </template>
    </div>
    <template #footer>
      <el-button type="primary" :disabled="!record?.has_artifact" @click="handleDownload"><el-icon><Download /></el-icon>下载结果产物</el-button>
      <el-button @click="emit('close')">关闭</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.info-section__title { margin-bottom: 10px; font-size: 14px; font-weight: 600; color: var(--app-text-primary); }
.info-section { margin-bottom: 20px; }
.result-json { max-height: 320px; overflow: auto; margin: 0; padding: 14px; border-radius: var(--app-radius); background: #111827; color: #e5e7eb; font-size: 12px; line-height: 1.6; white-space: pre-wrap; word-break: break-word; }
</style>
