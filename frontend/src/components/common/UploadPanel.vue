<script setup lang="ts">
import { ref } from 'vue'
import { UploadFilled } from '@element-plus/icons-vue'

const emit = defineEmits<{
  (e: 'select'): void
}>()

const isDragOver = ref(false)

function handleDragOver() {
  isDragOver.value = true
}

function handleDragLeave() {
  isDragOver.value = false
}

function handleDrop() {
  isDragOver.value = false
  emit('select')
}

function handleClick() {
  emit('select')
}
</script>

<template>
  <div
    class="upload-panel"
    :class="{ 'upload-panel--dragover': isDragOver }"
    @dragover.prevent="handleDragOver"
    @dragleave="handleDragLeave"
    @drop.prevent="handleDrop"
    @click="handleClick"
  >
    <div class="upload-panel__content">
      <el-icon :size="40" color="var(--app-primary)">
        <UploadFilled />
      </el-icon>
      <p class="upload-panel__title">拖拽图片到这里</p>
      <p class="upload-panel__subtitle">或点击选择文件</p>
      <p class="upload-panel__hint">支持大尺寸图像文件，单文件最大 6 GB</p>
    </div>
  </div>
</template>

<style scoped>
.upload-panel {
  border: 2px dashed var(--app-border);
  border-radius: var(--app-radius-lg);
  padding: 40px 20px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  background: var(--app-card-bg);
}

.upload-panel:hover,
.upload-panel--dragover {
  border-color: var(--app-primary);
  background-color: var(--el-color-primary-light-9);
}

.upload-panel__content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.upload-panel__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--app-text-primary);
  margin-top: 8px;
}

.upload-panel__subtitle {
  font-size: 14px;
  color: var(--app-primary);
}

.upload-panel__hint {
  font-size: 12px;
  color: var(--app-text-tertiary);
  margin-top: 4px;
}
</style>
