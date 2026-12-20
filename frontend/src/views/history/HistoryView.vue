<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import type { ResultResponse } from '@/types/api'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import HistoryDetailDialog from '@/components/history/HistoryDetailDialog.vue'
import { DataAnalysis, Search } from '@element-plus/icons-vue'
import * as resultsApi from '@/api/results'
import { formatDateTime } from '@/utils/status'

const searchQuery = ref('')
const filterStatus = ref('')
const taskIdFilter = ref('')
const records = ref<ResultResponse[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)
const detailVisible = ref(false)
const selectedRecord = ref<ResultResponse | null>(null)
const detailLoading = ref(false)

const filteredRecords = computed(() => {
  if (!searchQuery.value) return records.value
  const q = searchQuery.value.toLowerCase()
  return records.value.filter((r) => {
    const name = r.result_name || r.result_id || ''
    return name.toLowerCase().includes(q)
  })
})

async function fetchRecords() {
  loading.value = true
  try {
    const data = await resultsApi.getResults({
      page: page.value,
      page_size: pageSize.value,
      status: (filterStatus.value || undefined) as never,
      task_id: taskIdFilter.value.trim() || undefined,
    })
    records.value = data.items
    total.value = data.total
    page.value = data.page
    pageSize.value = data.page_size
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '获取历史记录失败')
  } finally {
    loading.value = false
  }
}

async function openDetail(record: ResultResponse) {
  selectedRecord.value = record
  detailVisible.value = true
  detailLoading.value = true
  try {
    selectedRecord.value = await resultsApi.getResult(record.result_id)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '获取结果详情失败')
  } finally {
    detailLoading.value = false
  }
}

function closeDetail() {
  detailVisible.value = false
  selectedRecord.value = null
}

async function handleDelete(record: ResultResponse) {
  try {
    await resultsApi.deleteResult(record.result_id)
    ElMessage.success('结果已删除')
    await fetchRecords()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '删除失败')
  }
}

onMounted(() => {
  fetchRecords()
})
</script>

<template>
  <div class="page-container">
    <PageHeader title="历史记录" description="查看已完成的 AI 图像处理结果" />

    <!-- Filter Bar -->
    <div class="app-card" style="margin-bottom: 20px">
      <div class="app-card__body">
        <div class="filter-bar">
          <el-select v-model="filterStatus" placeholder="状态" style="width: 120px" clearable @change="page = 1; fetchRecords()">
            <el-option label="全部状态" value="" />
            <el-option label="已生成" value="generated" />
            <el-option label="已删除" value="deleted" />
          </el-select>
          <el-input
            v-model="searchQuery"
            placeholder="搜索结果名称"
            :prefix-icon="Search"
            style="width: 200px"
            clearable
          />
          <el-input
            v-model="taskIdFilter"
            placeholder="按 task_id 筛选"
            style="width: 220px"
            clearable
            @keyup.enter="page = 1; fetchRecords()"
            @clear="page = 1; fetchRecords()"
          />
          <el-button @click="page = 1; fetchRecords()">查询</el-button>
        </div>
      </div>
    </div>

    <!-- Result Cards -->
    <el-row :gutter="20" v-loading="loading">
      <el-col
        v-for="record in filteredRecords"
        :key="record.result_id"
        :xs="24"
        :sm="12"
        :md="8"
        :lg="6"
        style="margin-bottom: 20px"
      >
        <div class="history-card">
          <div class="history-card__thumb">
            <el-icon :size="42"><DataAnalysis /></el-icon>
          </div>
          <div class="history-card__info">
            <div class="history-card__name">{{ record.result_name || record.result_id }}</div>
            <div style="margin: 8px 0">
              <StatusTag :status="record.status" />
            </div>
            <div class="history-card__meta">
              <span>{{ record.result_type }}</span>
              <span>{{ formatDateTime(record.created_at) }}</span>
            </div>
          </div>
          <div class="history-card__actions">
            <el-button type="primary" link size="small" @click="openDetail(record)">
              查看详情
            </el-button>
            <el-button
              v-if="record.status === 'generated'"
              type="danger"
              link
              size="small"
              @click="handleDelete(record)"
            >
              删除
            </el-button>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- Empty State -->
    <div v-if="!loading && filteredRecords.length === 0" class="empty-state">
      <el-empty description="暂无历史记录" />
    </div>

    <div class="table-footer" v-if="total > pageSize">
      <el-pagination
        :total="total"
        :page-size="pageSize"
        :current-page="page"
        layout="total, prev, pager, next"
        small
        @current-change="(p: number) => { page = p; fetchRecords() }"
      />
    </div>

    <HistoryDetailDialog
      :visible="detailVisible"
      :record="selectedRecord"
      :loading="detailLoading"
      @close="closeDetail"
    />
  </div>
</template>

<style scoped>
.history-card {
  background: var(--app-card-bg);
  border-radius: var(--app-radius-lg);
  border: 1px solid var(--app-border);
  box-shadow: var(--app-shadow-sm);
  overflow: hidden;
  transition: box-shadow 0.2s;
}

.history-card:hover {
  box-shadow: var(--app-shadow-lg);
}

.history-card__thumb {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 120px;
  background: var(--app-border-light);
}

.history-card__info {
  padding: 12px 16px;
}

.history-card__name {
  font-size: 14px;
  font-weight: 600;
  color: var(--app-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-card__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  justify-content: space-between;
  font-size: 12px;
  color: var(--app-text-tertiary);
}

.history-card__actions {
  display: flex;
  justify-content: space-between;
  padding: 8px 16px 12px;
  border-top: 1px solid var(--app-border-light);
}

.empty-state {
  padding: 60px 0;
}

.table-footer {
  display: flex;
  justify-content: flex-end;
  padding-top: 8px;
}
</style>
