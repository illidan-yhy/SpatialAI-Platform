<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import UploadDetailDialog from '@/components/uploads/UploadDetailDialog.vue'
import * as adminUploadsApi from '@/api/adminUploads'
import { formatBytes, formatDateTime } from '@/utils/status'
import type { AdminUploadResponse, UploadResponse, UploadStatus } from '@/types/api'

const uploads = ref<AdminUploadResponse[]>([])
const loading = ref(false)
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const statusFilter = ref<UploadStatus | ''>('')
const userIdFilter = ref<number | undefined>()
const keyword = ref('')
const detailVisible = ref(false)
const selectedUpload = ref<AdminUploadResponse | null>(null)

async function loadUploads(targetPage = page.value) {
  loading.value = true
  try {
    const data = await adminUploadsApi.getUploads({
      page: targetPage,
      page_size: pageSize.value,
      status: statusFilter.value || undefined,
      user_id: userIdFilter.value,
      keyword: keyword.value.trim() || undefined,
    })
    uploads.value = data.items
    total.value = data.total
    page.value = data.page
    pageSize.value = data.page_size
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '获取全部上传文件失败')
  } finally {
    loading.value = false
  }
}

function openDetail(upload: AdminUploadResponse) {
  selectedUpload.value = upload
  detailVisible.value = true
}

async function downloadUpload(upload: UploadResponse) {
  try {
    await adminUploadsApi.downloadUpload(upload.upload_id, upload.original_filename)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '下载失败')
  }
}

async function deleteUpload(upload: AdminUploadResponse) {
  try {
    await ElMessageBox.confirm(
      `确定删除用户“${upload.username}”上传的“${upload.original_filename}”吗？`,
      '删除用户上传文件',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
    await adminUploadsApi.deleteUpload(upload.upload_id)
    if (selectedUpload.value?.upload_id === upload.upload_id) detailVisible.value = false
    ElMessage.success('上传文件已删除')
    await loadUploads(page.value)
  } catch (err) {
    if (err === 'cancel' || err === 'close') return
    ElMessage.error(err instanceof Error ? err.message : '删除失败')
  }
}

function resetFilters() {
  statusFilter.value = ''
  userIdFilter.value = undefined
  keyword.value = ''
  void loadUploads(1)
}

onMounted(() => loadUploads(1))
</script>

<template>
  <div class="page-container">
    <PageHeader title="上传管理" description="查看、筛选、下载和删除所有用户的上传文件" />

    <div class="table-container">
      <div class="table-toolbar">
        <div class="table-toolbar__left">
          <el-input
            v-model="keyword"
            clearable
            placeholder="搜索文件名或上传编号"
            style="width: 220px"
            @keyup.enter="loadUploads(1)"
            @clear="loadUploads(1)"
          />
          <el-input-number
            v-model="userIdFilter"
            :min="1"
            :controls="false"
            placeholder="用户 ID"
            style="width: 120px"
            @keyup.enter="loadUploads(1)"
          />
          <el-select v-model="statusFilter" clearable placeholder="上传状态" style="width: 130px" @change="loadUploads(1)">
            <el-option label="待上传" value="created" />
            <el-option label="上传中" value="uploading" />
            <el-option label="已暂停" value="paused" />
            <el-option label="已完成" value="completed" />
            <el-option label="失败" value="failed" />
          </el-select>
          <el-button type="primary" @click="loadUploads(1)">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </div>
      </div>

      <el-table v-loading="loading" :data="uploads" stripe row-key="upload_id" empty-text="暂无上传记录" style="width: 100%">
        <el-table-column label="所属用户" width="150">
          <template #default="{ row }">
            <div>{{ row.username }}</div>
            <div class="owner-id">ID: {{ row.user_id }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="original_filename" label="文件名" min-width="220" show-overflow-tooltip />
        <el-table-column label="文件大小" width="110">
          <template #default="{ row }">{{ formatBytes(row.total_size) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }"><StatusTag :status="row.status" /></template>
        </el-table-column>
        <el-table-column label="上传时间" width="190">
          <template #default="{ row }">{{ formatDateTime(row.completed_at || row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="190" fixed="right">
          <template #default="{ row }">
            <el-button link size="small" @click="openDetail(row)">详情</el-button>
            <el-button v-if="row.status === 'completed'" type="success" link size="small" @click="downloadUpload(row)">下载</el-button>
            <el-button v-if="row.status !== 'deleted'" type="danger" link size="small" @click="deleteUpload(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <el-pagination
          :total="total"
          :page-size="pageSize"
          :current-page="page"
          layout="total, prev, pager, next"
          small
          @current-change="loadUploads"
        />
      </div>
    </div>

    <UploadDetailDialog
      :visible="detailVisible"
      :record="selectedUpload"
      allow-download
      @close="detailVisible = false"
      @download="downloadUpload"
    />
  </div>
</template>

<style scoped>
.table-toolbar { display: flex; justify-content: space-between; margin-bottom: 16px; }
.table-toolbar__left { display: flex; flex-wrap: wrap; gap: 8px; }
.table-footer { display: flex; justify-content: flex-end; margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--app-border-light); }
.owner-id { margin-top: 2px; color: var(--app-text-tertiary); font-size: 12px; }
</style>
