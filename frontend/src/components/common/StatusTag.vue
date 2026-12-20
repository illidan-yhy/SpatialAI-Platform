<script setup lang="ts">
import { computed } from 'vue'
import {
  taskStatusLabels,
  taskStatusColors,
  uploadStatusLabels,
  uploadStatusColors,
  resultStatusLabels,
  resultStatusColors,
} from '@/utils/status'

const props = defineProps<{
  status: string
}>()

const statusTypeMap: Record<string, string> = {
  ...taskStatusColors,
  ...uploadStatusColors,
  ...resultStatusColors,
  enabled: 'success',
  disabled: 'info',
  locked: 'danger',
  online: 'success',
  offline: 'info',
  maintenance: 'warning',
  available: 'success',
  comingSoon: 'info',
}

const statusLabelMap: Record<string, string> = {
  ...taskStatusLabels,
  ...uploadStatusLabels,
  ...resultStatusLabels,
  enabled: '启用',
  disabled: '禁用',
  locked: '锁定',
  online: '运行中',
  offline: '已离线',
  maintenance: '维护中',
  available: '可用',
  comingSoon: '即将开放',
}

const tagType = computed(() => statusTypeMap[props.status] || 'info')
const label = computed(() => statusLabelMap[props.status] || props.status)
</script>

<template>
  <el-tag :type="tagType" size="small" effect="light" round>
    {{ label }}
  </el-tag>
</template>
