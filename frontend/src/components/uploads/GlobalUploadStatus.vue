<script setup lang="ts">
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { useUploadsStore } from '@/stores/uploads'

const uploads = useUploadsStore()

async function pauseUpload() {
  try {
    await uploads.pause()
    ElMessage.success('上传已暂停，已完成的分片会保留')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '暂停上传失败')
  }
}

function resumeUpload() {
  void uploads.resume().catch((error) => {
    ElMessage.error(error instanceof Error ? error.message : '恢复上传失败')
  })
}

async function cancelUpload() {
  try {
    await ElMessageBox.confirm(
      '取消后会删除服务器上已经上传的分片，且不能恢复，是否继续？',
      '取消上传',
      { type: 'warning', confirmButtonText: '取消上传', cancelButtonText: '继续上传' },
    )
    await uploads.cancel()
    ElMessage.success('上传已取消')
  } catch (error) {
    if (error === 'cancel' || error === 'close') return
    ElMessage.error(error instanceof Error ? error.message : '取消上传失败')
  }
}
</script>

<template>
  <div
    v-if="uploads.activeUpload && ['uploading', 'paused'].includes(uploads.activeUpload.phase)"
    class="global-upload"
  >
    <div class="global-upload__header">
      <el-icon><UploadFilled /></el-icon>
      <span class="global-upload__name">{{ uploads.activeUpload.name }}</span>
      <el-tag :type="uploads.activeUpload.phase === 'paused' ? 'warning' : 'primary'" size="small">
        {{ uploads.activeUpload.phase === 'paused' ? '已暂停' : '上传中' }}
      </el-tag>
    </div>
    <el-progress :percentage="uploads.activeUpload.progress" :stroke-width="8" />
    <div class="global-upload__meta">
      <span>{{ uploads.activeUpload.speed }}</span>
      <span>剩余 {{ uploads.activeUpload.remaining }}</span>
    </div>
    <div class="global-upload__actions">
      <el-button
        v-if="uploads.activeUpload.phase === 'uploading'"
        size="small"
        :disabled="!uploads.activeUpload.uploadId"
        @click="pauseUpload"
      >
        暂停
      </el-button>
      <el-button v-else size="small" type="primary" @click="resumeUpload">继续上传</el-button>
      <el-button size="small" type="danger" plain @click="cancelUpload">取消上传</el-button>
    </div>
  </div>
</template>

<style scoped>
.global-upload {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 2000;
  width: 340px;
  padding: 16px;
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius-lg);
  background: var(--app-card-bg);
  box-shadow: var(--app-shadow-lg);
}

.global-upload__header { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.global-upload__name { flex: 1; overflow: hidden; font-size: 14px; font-weight: 600; text-overflow: ellipsis; white-space: nowrap; }
.global-upload__meta { display: flex; justify-content: space-between; margin-top: 4px; color: var(--app-text-tertiary); font-size: 12px; }
.global-upload__actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px; }
</style>
