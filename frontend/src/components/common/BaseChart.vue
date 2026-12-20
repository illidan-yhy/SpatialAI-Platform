<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts'

const props = withDefaults(
  defineProps<{
    option: echarts.EChartsOption
    height?: string
    loading?: boolean
  }>(),
  {
    height: '300px',
    loading: false,
  },
)

const chartRef = ref<HTMLDivElement>()
let chartInstance: echarts.ECharts | null = null

function initChart() {
  if (!chartRef.value) return
  chartInstance = echarts.init(chartRef.value)
  chartInstance.setOption(props.option)
}

function resizeChart() {
  chartInstance?.resize()
}

function disposeChart() {
  chartInstance?.dispose()
  chartInstance = null
}

onMounted(() => {
  initChart()
  window.addEventListener('resize', resizeChart)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeChart)
  disposeChart()
})

watch(
  () => props.option,
  () => {
    if (chartInstance) {
      chartInstance.setOption(props.option, true)
    } else {
      initChart()
    }
  },
  { deep: true },
)

watch(
  () => props.loading,
  (val) => {
    if (!chartInstance) return
    if (val) {
      chartInstance.showLoading()
    } else {
      chartInstance.hideLoading()
    }
  },
)
</script>

<template>
  <div ref="chartRef" :style="{ height, width: '100%' }" class="base-chart"></div>
</template>

<style scoped>
.base-chart {
  min-height: 200px;
}
</style>
