<script setup lang="ts">
import { PictureFilled } from '@element-plus/icons-vue'

withDefaults(
  defineProps<{
    uploadId: string
    alt?: string
    available?: boolean
    adminMode?: boolean
  }>(),
  {
    alt: '上传文件缩略图',
    available: true,
    adminMode: false,
  },
)
</script>

<template>
  <div class="upload-thumbnail">
    <div class="upload-thumbnail__placeholder">
      <el-icon :size="24"><PictureFilled /></el-icon>
      <span>暂无预览</span>
    </div>
  </div>
</template>

<style scoped>
.upload-thumbnail {
  width: 72px;
  height: 54px;
  overflow: hidden;
  border: 1px solid var(--app-border-light);
  border-radius: var(--app-radius);
  background: var(--app-border-light);
}

.upload-thumbnail__placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  color: var(--app-text-tertiary);
  font-size: 10px;
}
</style>
