<script setup lang="ts">
import { type Component } from 'vue'

withDefaults(
  defineProps<{
    title: string
    value: string | number
    suffix?: string
    subtitle?: string
    icon?: Component
    color?: string
  }>(),
  {
    suffix: '',
    subtitle: '',
    color: 'var(--app-primary)',
  },
)
</script>

<template>
  <div class="kpi-card">
    <div v-if="icon" class="kpi-card__icon" :style="{ backgroundColor: color + '15', color: color }">
      <el-icon :size="24">
        <component :is="icon" />
      </el-icon>
    </div>
    <div class="kpi-card__info">
      <div class="kpi-card__label">{{ title }}</div>
      <div class="kpi-card__value">
        {{ value }}<span class="kpi-card__suffix">{{ suffix }}</span>
      </div>
      <div v-if="subtitle" class="kpi-card__subtitle">{{ subtitle }}</div>
    </div>
  </div>
</template>

<style scoped>
.kpi-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px 24px;
  background: var(--app-card-bg);
  border-radius: var(--app-radius-lg);
  border: 1px solid var(--app-border);
  box-shadow: var(--app-shadow-sm);
  transition: box-shadow 0.2s;
}

.kpi-card:hover {
  box-shadow: var(--app-shadow-lg);
}

.kpi-card__icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  border-radius: var(--app-radius);
  flex-shrink: 0;
}

.kpi-card__info {
  flex: 1;
  min-width: 0;
}

.kpi-card__label {
  font-size: 13px;
  color: var(--app-text-secondary);
  margin-bottom: 4px;
}

.kpi-card__value {
  font-size: 28px;
  font-weight: 700;
  color: var(--app-text-primary);
  line-height: 1.2;
}

.kpi-card__suffix {
  font-size: 14px;
  font-weight: 400;
  color: var(--app-text-secondary);
  margin-left: 4px;
}

.kpi-card__subtitle {
  font-size: 12px;
  color: var(--app-text-tertiary);
  margin-top: 4px;
}
</style>
