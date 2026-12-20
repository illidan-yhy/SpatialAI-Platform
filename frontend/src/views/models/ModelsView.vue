<script setup lang="ts">
import { mockModelService } from '@/mock/models'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'

const model = mockModelService
</script>

<template>
  <div class="page-container">
    <PageHeader title="模型服务" description="查看当前 vLLM 模型服务状态" />

    <!-- Model Overview -->
    <el-row :gutter="20" style="margin-bottom: 20px">
      <el-col :span="16">
        <div class="app-card">
          <div class="app-card__header">当前模型</div>
          <div class="app-card__body">
            <el-descriptions :column="2" border size="small">
              <el-descriptions-item label="模型名称">{{ model.name }}</el-descriptions-item>
              <el-descriptions-item label="服务状态">
                <StatusTag :status="model.status" />
              </el-descriptions-item>
              <el-descriptions-item label="API 地址" :span="2">
                <code>{{ model.apiUrl }}</code>
              </el-descriptions-item>
              <el-descriptions-item label="GPU 使用率">
                <el-progress
                  :percentage="model.gpuUsage"
                  :color="model.gpuUsage > 80 ? 'var(--app-danger)' : 'var(--app-primary)'"
                  :stroke-width="16"
                  :text-inside="true"
                />
              </el-descriptions-item>
              <el-descriptions-item label="显存使用">
                {{ model.memoryUsed }} GB / {{ model.memoryTotal }} GB
              </el-descriptions-item>
              <el-descriptions-item label="队列任务">
                <el-tag type="warning">{{ model.queueTasks }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="模型版本">{{ model.version }}</el-descriptions-item>
            </el-descriptions>
          </div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="app-card" style="height: 100%">
          <div class="app-card__header">服务状态</div>
          <div class="app-card__body" style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: calc(100% - 50px)">
            <div :style="{
              width: '120px',
              height: '120px',
              borderRadius: '50%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              background: 'conic-gradient(var(--app-success) ' + model.gpuUsage + '%, var(--app-border-light) ' + model.gpuUsage + '%)',
              marginBottom: '16px',
            }">
              <div style="width: 80px; height: 80px; border-radius: 50%; background: white; display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: 700; color: var(--app-text-primary)">
                {{ model.gpuUsage }}%
              </div>
            </div>
            <p style="font-size: 14px; color: var(--app-text-secondary)">GPU 使用率</p>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- Model Capabilities -->
    <div class="app-card">
      <div class="app-card__header">模型能力</div>
      <div class="app-card__body">
        <el-row :gutter="20">
          <el-col
            v-for="cap in model.capabilities"
            :key="cap.name"
            :span="8"
          >
            <div class="cap-card" :class="{ 'cap-card--coming': cap.status === 'comingSoon' }">
              <div class="cap-card__name">{{ cap.name }}</div>
              <StatusTag :status="cap.status" />
            </div>
          </el-col>
        </el-row>
      </div>
    </div>
  </div>
</template>

<style scoped>
.cap-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  background: var(--app-border-light);
  border-radius: var(--app-radius);
  border: 1px solid var(--app-border);
}

.cap-card--coming {
  opacity: 0.6;
}

.cap-card__name {
  font-size: 14px;
  font-weight: 600;
  color: var(--app-text-primary);
}
</style>
