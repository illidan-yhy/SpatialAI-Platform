<script setup lang="ts">
import { useRouter } from 'vue-router'
import { mockDashboardStats, mockTrendData, mockRecentTasks } from '@/mock/dashboard'
import { mockModelService } from '@/mock/models'
import type { TrendItem } from '@/types/dashboard'
import PageHeader from '@/components/common/PageHeader.vue'
import KpiCard from '@/components/common/KpiCard.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import BaseChart from '@/components/common/BaseChart.vue'
import UploadPanel from '@/components/common/UploadPanel.vue'
import {
  DataBoard,
  PictureFilled,
  SuccessFilled,
  DataAnalysis,
} from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { formatDateTime } from '@/utils/status'

const router = useRouter()
const stats = mockDashboardStats
const trendData = mockTrendData
const recentTasks = mockRecentTasks
const modelService = mockModelService

const trendOption: echarts.EChartsOption = {
  tooltip: {
    trigger: 'axis',
  },
  grid: {
    left: '3%',
    right: '4%',
    bottom: '3%',
    containLabel: true,
  },
  xAxis: {
    type: 'category',
    data: trendData.map((d: TrendItem) => d.date),
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { color: '#9ca3af', fontSize: 12 },
  },
  yAxis: {
    type: 'value',
    splitLine: { lineStyle: { color: '#f3f4f6' } },
    axisLabel: { color: '#9ca3af', fontSize: 12 },
  },
  series: [
    {
      type: 'line',
      data: trendData.map((d: TrendItem) => d.count),
      smooth: true,
      lineStyle: { color: '#2563eb', width: 3 },
      itemStyle: { color: '#2563eb' },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(37,99,235,0.2)' },
          { offset: 1, color: 'rgba(37,99,235,0.02)' },
        ]),
      },
    },
  ],
}

function goToProcess() {
  router.push('/process')
}

function goToModels() {
  router.push('/models')
}
</script>

<template>
  <div class="page-container">
    <PageHeader title="工作台" description="欢迎回来，查看系统运行状态概览" />

    <!-- KPI Cards -->
    <el-row :gutter="20" class="kpi-row">
      <el-col :xs="12" :sm="12" :md="6">
        <KpiCard
          title="今日处理任务"
          :value="stats.todayProcessed"
          subtitle="较昨日 +12%"
          :icon="DataBoard"
          color="var(--app-primary)"
        />
      </el-col>
      <el-col :xs="12" :sm="12" :md="6">
        <KpiCard
          title="处理中任务"
          :value="stats.runningTasks"
          subtitle="平均等待 3 分钟"
          :icon="PictureFilled"
          color="var(--app-accent)"
        />
      </el-col>
      <el-col :xs="12" :sm="12" :md="6">
        <KpiCard
          title="处理成功率"
          :value="stats.successRate"
          subtitle="稳定运行"
          :icon="SuccessFilled"
          color="var(--app-success)"
        />
      </el-col>
      <el-col :xs="12" :sm="12" :md="6">
        <KpiCard
          title="存储使用量"
          :value="stats.storageUsed"
          suffix="GB"
          subtitle="65%"
          :icon="DataAnalysis"
          color="var(--app-warning)"
        />
      </el-col>
    </el-row>

    <!-- Middle Section -->
    <el-row :gutter="20" class="middle-row">
      <el-col :span="14">
        <div class="app-card">
          <div class="app-card__header">快速开始</div>
          <div class="app-card__body">
            <UploadPanel @select="goToProcess" />
          </div>
        </div>
      </el-col>
      <el-col :span="10">
        <div class="app-card">
          <div class="app-card__header">模型服务状态</div>
          <div class="app-card__body">
            <div class="model-info">
              <div class="model-info__item">
                <span class="model-info__label">vLLM 服务</span>
                <StatusTag status="online" />
              </div>
              <div class="model-info__item">
                <span class="model-info__label">当前模型</span>
                <span class="model-info__value">{{ modelService.name }}</span>
              </div>
              <div class="model-info__item">
                <span class="model-info__label">GPU 使用率</span>
                <el-progress
                  :percentage="modelService.gpuUsage"
                  :color="modelService.gpuUsage > 80 ? 'var(--app-danger)' : 'var(--app-primary)'"
                  :stroke-width="12"
                  :text-inside="true"
                />
              </div>
              <div class="model-info__item">
                <span class="model-info__label">队列任务</span>
                <span class="model-info__value">{{ modelService.queueTasks }}</span>
              </div>
              <el-button type="primary" link class="model-info__btn" @click="goToModels">
                查看模型服务
              </el-button>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- Bottom Section -->
    <el-row :gutter="20" class="bottom-row">
      <el-col :span="14">
        <div class="app-card">
          <div class="app-card__header">最近 7 天任务趋势</div>
          <div class="app-card__body">
            <BaseChart :option="trendOption" height="260px" />
          </div>
        </div>
      </el-col>
      <el-col :span="10">
        <div class="app-card">
          <div class="app-card__header">最近处理任务</div>
          <div class="app-card__body">
            <el-table :data="recentTasks" stripe style="width: 100%" size="small">
              <el-table-column prop="fileName" label="文件名" min-width="120" show-overflow-tooltip />
              <el-table-column label="状态" width="80">
                <template #default="{ row }">
                  <StatusTag :status="row.status" />
                </template>
              </el-table-column>
              <el-table-column prop="time" label="时间" width="100">
                <template #default="{ row }">{{ formatDateTime(row.time) }}</template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.kpi-row {
  margin-bottom: 20px;
}

.middle-row {
  margin-bottom: 20px;
}

.bottom-row {
  margin-bottom: 0;
}

.model-info {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.model-info__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.model-info__label {
  font-size: 13px;
  color: var(--app-text-secondary);
}

.model-info__value {
  font-size: 13px;
  color: var(--app-text-primary);
  font-weight: 500;
}

.model-info__btn {
  margin-top: 8px;
}
</style>
