<script setup lang="ts">
import { Tools } from '@element-plus/icons-vue'

defineProps<{
  title?: string
  description?: string
}>()
</script>

<template>
  <div class="coming-soon">
    <div class="coming-soon__content">
      <el-icon :size="64" color="var(--app-text-tertiary)">
        <Tools />
      </el-icon>
      <h3>{{ title || '即将开放' }}</h3>
      <p>{{ description || '功能正在开发中，敬请期待……' }}</p>
    </div>
  </div>
</template>

<style scoped>
.coming-soon {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 400px;
  background: var(--app-card-bg);
  border-radius: var(--app-radius-lg);
  border: 1px solid var(--app-border);
}

.coming-soon__content {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.coming-soon__content h3 {
  font-size: 20px;
  color: var(--app-text-primary);
  font-weight: 600;
}

.coming-soon__content p {
  font-size: 14px;
  color: var(--app-text-secondary);
}
</style>
