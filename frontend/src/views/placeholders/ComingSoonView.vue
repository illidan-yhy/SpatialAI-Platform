<script setup lang="ts">
import { useRoute } from 'vue-router'
import ComingSoon from '@/components/common/ComingSoon.vue'

const route = useRoute()
const titleMap: Record<string, string> = {
  '/agents': 'Agent 中心',
  '/knowledge': '知识库',
  '/workflow': '工作流',
}

const title = titleMap[route.path] || '即将开放'
</script>

<template>
  <div class="page-container">
    <ComingSoon :title="title" />
  </div>
</template>
