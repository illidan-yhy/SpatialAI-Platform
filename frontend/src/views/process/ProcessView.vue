<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import UploadDetailDialog from '@/components/uploads/UploadDetailDialog.vue'
import { useUploadsStore } from '@/stores/uploads'
import { useAuthStore } from '@/stores/auth'
import * as walletApi from '@/api/wallet'
import * as uploadsApi from '@/api/uploads'
import * as tasksApi from '@/api/tasks'
import * as resultsApi from '@/api/results'
import * as metadataApi from '@/api/metadata'
import { formatBytes, formatDateTime } from '@/utils/status'
import type { DiseaseOption, PanelOption, UploadResponse, WalletResponse, TaskResponse } from '@/types/api'
import { UploadFilled, Document, Loading, Download, Refresh } from '@element-plus/icons-vue'

type TaskPhase = 'none' | 'creating' | 'processing' | 'succeeded' | 'failed'

const fileInput = ref<HTMLInputElement>()
const resumeFileInput = ref<HTMLInputElement>()
const uploadStore = useUploadsStore()
const auth = useAuthStore()
const wallet = ref<WalletResponse | null>(null)
const pendingUpload = ref<UploadResponse | null>(null)
const pendingTask = ref<TaskResponse | null>(null)
const eligibilityReady = ref(false)
const eligibilityError = ref('')
const preparingUpload = ref(false)
const eligibilityTimer = ref<ReturnType<typeof setInterval> | null>(null)
let eligibilityRequest: Promise<boolean> | null = null

function refreshEligibility(): Promise<boolean> {
  if (eligibilityRequest) return eligibilityRequest
  eligibilityRequest = (async () => {
    try {
      if (!auth.currentUser) await auth.fetchCurrentUser()
      if (auth.isAdmin) {
        wallet.value = null
        pendingUpload.value = null
        pendingTask.value = null
      } else {
        // 按状态单独查服务器，不能依赖当前列表的筛选或分页。
        const [balance, created, uploading, paused, queued, running] = await Promise.all([
          walletApi.getWallet(),
          uploadsApi.getUploads({ status: 'created', page_size: 1 }),
          uploadsApi.getUploads({ status: 'uploading', page_size: 1 }),
          uploadsApi.getUploads({ status: 'paused', page_size: 1 }),
          tasksApi.getTasks({ status: 'queued', page_size: 1 }),
          tasksApi.getTasks({ status: 'running', page_size: 1 }),
        ])
        wallet.value = balance
        pendingUpload.value = created.items[0] ?? uploading.items[0] ?? paused.items[0] ?? null
        pendingTask.value = queued.items[0] ?? running.items[0] ?? null
      }
      eligibilityReady.value = true
      eligibilityError.value = ''
      return true
    } catch (err) {
      eligibilityReady.value = false
      eligibilityError.value = err instanceof Error ? err.message : '无法获取积分和任务状态，请刷新后重试'
      return false
    }
  })().finally(() => { eligibilityRequest = null })
  return eligibilityRequest
}

const uploadBlockReason = computed(() => {
  if (!eligibilityReady.value) return eligibilityError.value || '正在检查账户状态'
  if (auth.isAdmin) return ''
  if (pendingUpload.value) return `请先完成或取消上传：${pendingUpload.value.original_filename}`
  if (!wallet.value || wallet.value.available_points < 3000) return '可用积分不足 3000，请联系管理员充值'
  return ''
})
const uploadFile = computed(() => uploadStore.activeUpload)
const taskPhase = ref<TaskPhase>('none')
const taskError = ref('')
const resultText = ref('')
const resultId = ref('')
const resultDownloadable = ref(false)
const taskProgress = ref(0)
const taskStageMessage = ref('')
const timer = ref<ReturnType<typeof setInterval> | null>(null)
const metadataLoading = ref(false)
const diseases = ref<DiseaseOption[]>([])
const panels = ref<PanelOption[]>([])
const uploads = ref<UploadResponse[]>([])
const uploadsLoading = ref(false)
const uploadsPage = ref(1)
const uploadsPageSize = ref(10)
const uploadsTotal = ref(0)
const uploadStatusFilter = ref<UploadResponse['status'] | ''>('')
const detailVisible = ref(false)
const detailLoading = ref(false)
const detailRecord = ref<UploadResponse | null>(null)
const resumeTarget = ref<UploadResponse | null>(null)
const dragActive = ref(false)

const form = reactive({
  diseaseMode: 'preset' as 'preset' | 'manual',
  diseaseCode: '',
  diseaseName: '',
  panelCode: '',
})

const MAX_FILE_SIZE = 6 * 1024 * 1024 * 1024

function inferContentType(file: File) {
  if (file.type) return file.type
  const extension = file.name.split('.').pop()?.toLowerCase()
  const mimeByExtension: Record<string, string> = {
    jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', webp: 'image/webp',
    tif: 'image/tiff', tiff: 'image/tiff', bmp: 'image/bmp',
  }
  return extension ? mimeByExtension[extension] || 'application/octet-stream' : 'application/octet-stream'
}

async function loadUploads(page = uploadsPage.value) {
  uploadsLoading.value = true
  try {
    const data = await uploadsApi.getUploads({
      page,
      page_size: uploadsPageSize.value,
      status: uploadStatusFilter.value || undefined,
    })
    uploads.value = data.items
    uploadsPage.value = data.page
    uploadsPageSize.value = data.page_size
    uploadsTotal.value = data.total
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '获取上传记录失败')
  } finally {
    uploadsLoading.value = false
  }
}

async function openUploadDetail(upload: UploadResponse) {
  detailRecord.value = upload
  detailVisible.value = true
  detailLoading.value = true
  try {
    detailRecord.value = await uploadsApi.getUpload(upload.upload_id)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '获取上传详情失败')
  } finally {
    detailLoading.value = false
  }
}

async function deleteUpload(upload: UploadResponse) {
  try {
    await ElMessageBox.confirm(`确定删除“${upload.original_filename}”及其文件吗？`, '删除上传文件', { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' })
    if (uploadFile.value?.uploadId === upload.upload_id) {
      if (uploadFile.value.phase === 'uploading' || uploadFile.value.phase === 'paused') {
        await uploadStore.cancel()
      } else {
        await uploadsApi.deleteUpload(upload.upload_id)
        resetForm()
      }
    } else {
      await uploadsApi.deleteUpload(upload.upload_id)
    }
    if (detailRecord.value?.upload_id === upload.upload_id) detailVisible.value = false
    await loadUploads(1)
    await refreshEligibility()
    ElMessage.success('上传文件已删除')
  } catch (err) {
    if (err !== 'cancel' && err !== 'close') ElMessage.error(err instanceof Error ? err.message : '删除失败')
  }
}

async function renameUpload(upload: UploadResponse) {
  try {
    const { value } = await ElMessageBox.prompt('请输入新的文件名，不能修改文件扩展名', '重命名文件', {
      confirmButtonText: '保存',
      cancelButtonText: '取消',
      inputValue: upload.original_filename,
      inputValidator: (name: string) => {
        const trimmed = name.trim()
        if (!trimmed) return '文件名不能为空'
        if (trimmed.length > 500) return '文件名不能超过 500 个字符'
        return true
      },
    })
    const updated = await uploadsApi.renameUpload(upload.upload_id, value.trim())
    uploadStore.updateName(upload.upload_id, updated.original_filename)
    await loadUploads(uploadsPage.value)
    ElMessage.success('文件名修改成功')
  } catch (err) {
    if (err === 'cancel' || err === 'close') return
    ElMessage.error(err instanceof Error ? err.message : '重命名失败')
  }
}

function selectExistingUpload(upload: UploadResponse) {
  if (taskPhase.value === 'creating' || taskPhase.value === 'processing') {
    ElMessage.warning('当前任务正在处理中，暂时不能更换分析文件')
    return
  }
  if (uploadFile.value?.phase === 'uploading' || uploadFile.value?.phase === 'paused') {
    ElMessage.warning('请先暂停后取消当前上传，再选择其他文件进行分析')
    return
  }
  if (upload.status !== 'completed') {
    ElMessage.warning('只能选择已完成上传的文件进行分析')
    return
  }

  resetForm()
  uploadStore.selectCompleted(upload)
  ElMessage.success(`已选择 ${upload.original_filename}`)
}

async function loadMetadata() {
  metadataLoading.value = true
  try {
    const [diseaseData, panelData] = await Promise.all([
      metadataApi.getDiseases(),
      metadataApi.getPanels(),
    ])
    diseases.value = diseaseData
    panels.value = panelData
    form.panelCode = panelData.find((panel) => panel.is_default)?.code || ''
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '医学分析选项加载失败')
  } finally {
    metadataLoading.value = false
  }
}

function handleSelectFile() {
  if (preparingUpload.value || uploadBlockReason.value) return
  fileInput.value?.click()
}

function handleFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  processNewFile(file)
}

async function processNewFile(file: File) {
  if (preparingUpload.value || uploadStore.isUploading || uploadStore.isPaused) return
  if (file.size > MAX_FILE_SIZE) {
    ElMessage.error('单文件不能超过 6 GB')
    if (fileInput.value) fileInput.value.value = ''
    return
  }

  preparingUpload.value = true
  try {
    if (!await refreshEligibility()) throw new Error(eligibilityError.value)
    if (uploadBlockReason.value) throw new Error(uploadBlockReason.value)
    if (!auth.isAdmin) {
      await ElMessageBox.confirm(
        '创建上传将冻结 3000 积分。分析成功后消费，取消排队任务或最终失败时退回。未关联任务的上传预约默认 24 小时过期，由后端维护进程清理并退款。是否继续？',
        '确认冻结积分', { type: 'warning', confirmButtonText: '确认并上传', cancelButtonText: '取消' },
      )
    }
    resetForm()
    void uploadStore.startNew(file, inferContentType(file))
  } catch (err) {
    if (err !== 'cancel' && err !== 'close') ElMessage.error(err instanceof Error ? err.message : '无法开始上传')
  } finally {
    preparingUpload.value = false
    if (fileInput.value) fileInput.value.value = ''
  }
}

function handleDrop(event: DragEvent) {
  dragActive.value = false
  const file = event.dataTransfer?.files?.[0]
  if (file) processNewFile(file)
}

function chooseResumeFile(upload: UploadResponse) {
  if (uploadStore.isUploading) {
    ElMessage.warning('当前浏览器正在上传，请先暂停或等待上传完成')
    return
  }
  if (uploadStore.isPaused && uploadFile.value?.uploadId === upload.upload_id && uploadFile.value.file) {
    handleResumeUpload()
    return
  }
  resumeTarget.value = upload
  resumeFileInput.value?.click()
}

async function handleResumeFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  const target = resumeTarget.value
  input.value = ''
  if (!file || !target) return
  if (file.name !== target.original_filename || file.size !== target.total_size) {
    ElMessage.error('请选择与原上传记录文件名和大小一致的文件')
    return
  }
  try {
    void uploadStore.resumeExisting(file, target).catch((err) => {
      ElMessage.error(err instanceof Error ? err.message : '恢复上传失败')
    })
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '获取续传信息失败')
  }
}

async function handleResetUpload() {
  if (uploadFile.value?.phase === 'uploading' || uploadFile.value?.phase === 'paused') {
    try {
      await ElMessageBox.confirm('取消上传会删除当前未完成的上传会话，是否继续？', '取消上传', { type: 'warning' })
      await uploadStore.cancel()
      await loadUploads(1)
    } catch (err) {
      if (err === 'cancel' || err === 'close') return
      ElMessage.error(err instanceof Error ? err.message : '取消上传失败')
      return
    }
  }
  resetForm()
}

async function handlePauseUpload() {
  try {
    await uploadStore.pause()
    await loadUploads(1)
    ElMessage.success('上传已暂停')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '暂停上传失败')
  }
}

function handleResumeUpload() {
  void uploadStore.resume().catch((err) => {
    ElMessage.error(err instanceof Error ? err.message : '恢复上传失败')
  })
}

async function handleSubmit() {
  if (!uploadFile.value || uploadFile.value.phase !== 'complete') {
    ElMessage.warning('请先完成文件上传')
    return
  }
  if (form.diseaseMode === 'preset' && !form.diseaseCode) {
    ElMessage.warning('请选择肿瘤类型')
    return
  }
  if (form.diseaseMode === 'manual' && !form.diseaseName.trim()) {
    ElMessage.warning('请输入疾病名称')
    return
  }
  if (taskPhase.value === 'creating' || taskPhase.value === 'processing') return

  taskPhase.value = 'creating'
  taskError.value = ''
  resultText.value = ''

  try {
    if (!await refreshEligibility()) throw new Error(eligibilityError.value)
    if (!auth.isAdmin) {
      if (pendingTask.value) throw new Error('当前已有排队中或分析中的任务，请等待完成后再提交')
      const existing = await tasksApi.getTasks({ upload_id: uploadFile.value.uploadId, page_size: 1 })
      if (existing.total > 0) throw new Error('当前上传已经创建过分析任务，请选择新的上传文件')
    }
    const task = await tasksApi.createTask({
      upload_id: uploadFile.value.uploadId,
      task_type: 'spatial_omics_pipeline',
      model_name: null,
      parameters: {
        pipeline_name: 'as_virtual_transcriptomics',
        ...(form.diseaseMode === 'preset'
          ? { disease_code: form.diseaseCode }
          : { disease_name: form.diseaseName.trim() }),
        ...(form.panelCode ? { panel_code: form.panelCode } : {}),
      },
    })
    taskPhase.value = 'processing'
    taskProgress.value = task.progress
    taskStageMessage.value = task.stage_message || '任务已进入队列'
    pollWorkflow(uploadFile.value.uploadId, task.task_id)
    void refreshEligibility()
  } catch (err) {
    taskPhase.value = 'failed'
    taskError.value = err instanceof Error ? err.message : '创建任务失败'
    void refreshEligibility()
  }
}

function pollWorkflow(uploadId: string, taskId: string) {
  if (timer.value) clearInterval(timer.value)
  timer.value = setInterval(async () => {
    try {
      const progress = await uploadsApi.getWorkflowProgress(uploadId)
      taskProgress.value = progress.overall_progress
      taskStageMessage.value = `${progress.stage_label}：${progress.message}`
      if (progress.stage === 'completed' || progress.task_status === 'succeeded') {
        clearTimer()
        void refreshEligibility()
        taskPhase.value = 'succeeded'
        const result = await tasksApi.getTaskResult(taskId)
        resultId.value = result.result_id
        resultDownloadable.value = result.has_artifact
        resultText.value =
          (result.result_json?.response_text as string) ||
          (result.result_json?.message as string) || '空间组学分析已完成'
      } else if (progress.stage === 'failed' || progress.task_status === 'failed') {
        clearTimer()
        void refreshEligibility()
        taskPhase.value = 'failed'
        taskError.value = progress.message || '任务处理失败'
      } else if (progress.stage === 'cancelled' || progress.task_status === 'cancelled') {
        clearTimer()
        void refreshEligibility()
        taskPhase.value = 'failed'
        taskError.value = '任务已取消'
      }
    } catch {
      // 轮询失败，停止轮询
      clearTimer()
      taskPhase.value = 'failed'
      taskError.value = '获取任务状态失败'
    }
  }, 2000)
}

function clearTimer() {
  if (timer.value) clearInterval(timer.value)
  timer.value = null
}

function resetForm() {
  clearTimer()
  uploadStore.clear()
  taskPhase.value = 'none'
  taskError.value = ''
  resultText.value = ''
  resultId.value = ''
  resultDownloadable.value = false
  taskProgress.value = 0
  taskStageMessage.value = ''
  if (fileInput.value) {
    fileInput.value.value = ''
  }
}

const canSubmit = computed(
  () =>
    uploadFile.value?.phase === 'complete' &&
    (taskPhase.value === 'none' || taskPhase.value === 'failed') &&
    eligibilityReady.value &&
    (auth.isAdmin || !pendingTask.value) &&
    (form.diseaseMode === 'preset' ? Boolean(form.diseaseCode) : Boolean(form.diseaseName.trim())),
)

async function handleDownload() {
  if (!resultId.value || !resultDownloadable.value) return
  try {
    await resultsApi.downloadResultInBrowser(resultId.value)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '下载失败')
  }
}

onMounted(() => {
  void Promise.all([loadMetadata(), loadUploads(1), refreshEligibility()])
  eligibilityTimer.value = setInterval(() => void refreshEligibility(), 15000)
})
watch(() => uploadStore.revision, () => {
  void loadUploads(1)
  void refreshEligibility()
})
watch(
  () => uploadStore.activeUpload?.phase,
  (phase, previous) => {
    if (phase === 'complete' && previous !== 'complete') ElMessage.success('文件上传完成')
    if (phase === 'failed' && uploadStore.activeUpload?.error) {
      ElMessage.error(uploadStore.activeUpload.error)
    }
  },
)
onUnmounted(() => {
  clearTimer()
  if (eligibilityTimer.value) clearInterval(eligibilityTimer.value)
})
</script>

<template>
  <div class="page-container">
    <PageHeader title="空间组学分析" description="上传医学影像并配置肿瘤分析参数" />

    <div class="app-card account-status">
      <div v-if="auth.isAdmin">管理员上传和分析不冻结、不消费积分，不受普通用户的单会话限制。</div>
      <div v-else>
        <span>可用积分：{{ eligibilityReady && wallet ? wallet.available_points : '--' }}　冻结积分：{{ eligibilityReady && wallet ? wallet.frozen_points : '--' }}</span>
        <p>标准分析 3000 积分：上传时冻结，提交任务不重复冻结；成功消费，取消排队任务或最终失败退回。上传预约默认保留 24 小时。</p>
        <router-link to="/wallet">查看钱包与积分流水</router-link>
      </div>
      <el-button @click="refreshEligibility">刷新账户状态</el-button>
    </div>
    <el-alert v-if="eligibilityError" :title="eligibilityError" type="error" :closable="false" show-icon />
    <el-alert v-if="!auth.isAdmin && pendingUpload" type="warning" :closable="false" show-icon class="account-alert">
      <template #title>已有未完成上传：{{ pendingUpload.original_filename }}，请继续或取消后再上传新文件。</template>
      <el-button link type="primary" @click="chooseResumeFile(pendingUpload)">继续上传</el-button>
      <el-button link type="danger" @click="deleteUpload(pendingUpload)">取消此上传</el-button>
    </el-alert>
    <el-alert v-if="!auth.isAdmin && pendingTask" type="warning" :closable="false" show-icon class="account-alert">
      <template #title>任务 {{ pendingTask.task_id }} 正在排队或分析中，暂不能提交新的分析任务。</template>
      <router-link to="/tasks">前往任务中心查看或取消排队任务</router-link>
    </el-alert>

    <div class="app-card uploads-card">
      <div class="app-card__header uploads-card__header">
        <div>
          <div>我的上传文件</div>
          <div class="uploads-card__hint">可查看文件详情；选择已完成的文件后即可提交分析。</div>
        </div>
        <div class="uploads-card__actions">
          <el-select v-model="uploadStatusFilter" clearable placeholder="上传状态" style="width: 130px" @change="loadUploads(1)">
            <el-option label="待上传" value="created" /><el-option label="上传中" value="uploading" />
            <el-option label="已暂停" value="paused" />
            <el-option label="已完成" value="completed" /><el-option label="失败" value="failed" /><el-option label="已删除" value="deleted" />
          </el-select>
          <el-button :loading="uploadsLoading" @click="loadUploads(uploadsPage)"><el-icon><Refresh /></el-icon>刷新</el-button>
        </div>
      </div>
      <div class="app-card__body">
        <el-table
          v-loading="uploadsLoading"
          :data="uploads"
          stripe
          row-key="upload_id"
          empty-text="暂无上传记录，请先上传医学影像"
          style="width: 100%"
        >
          <el-table-column prop="original_filename" label="文件名" min-width="220" show-overflow-tooltip />
          <el-table-column label="文件大小" width="110">
            <template #default="{ row }">{{ formatBytes(row.total_size) }}</template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }"><StatusTag :status="row.status" /></template>
          </el-table-column>
          <el-table-column label="上传时间" width="190">
            <template #default="{ row }">
              {{ formatDateTime(row.completed_at || row.created_at) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="350" fixed="right">
            <template #default="{ row }">
              <el-button link size="small" @click="openUploadDetail(row)">详情</el-button>
              <el-button v-if="row.status !== 'deleted'" type="primary" link size="small" @click="renameUpload(row)">重命名</el-button>
              <el-button v-if="row.status === 'created' || row.status === 'uploading' || row.status === 'paused'" type="warning" link size="small" @click="chooseResumeFile(row)">继续上传</el-button>
              <el-button
                type="primary"
                size="small"
                :plain="uploadFile?.uploadId !== row.upload_id"
                :disabled="row.status !== 'completed' || taskPhase === 'creating' || taskPhase === 'processing'"
                @click="selectExistingUpload(row)"
              >
                {{ uploadFile?.uploadId === row.upload_id ? '已选择' : '选择分析' }}
              </el-button>
              <el-button v-if="row.status !== 'deleted'" type="danger" link size="small" @click="deleteUpload(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>

        <div v-if="uploadsTotal > uploadsPageSize" class="uploads-pagination">
          <el-pagination
            :total="uploadsTotal"
            :page-size="uploadsPageSize"
            :current-page="uploadsPage"
            layout="total, prev, pager, next"
            @current-change="loadUploads"
          />
        </div>
      </div>
    </div>

    <el-row :gutter="20">
      <!-- Left: Upload Area -->
      <el-col :span="12">
        <div class="app-card">
          <div class="app-card__header">上传新文件或查看当前选择</div>
          <div class="app-card__body">
            <input
              ref="fileInput"
              type="file"
              accept=".jpg,.jpeg,.png,.webp,.tif,.tiff,.bmp"
              style="display: none"
              @change="handleFileChange"
            />
            <input ref="resumeFileInput" type="file" accept=".jpg,.jpeg,.png,.webp,.tif,.tiff,.bmp" style="display: none" @change="handleResumeFile" />

            <div
              v-if="!uploadFile"
              class="upload-zone"
              :class="{ 'upload-zone--active': dragActive }"
              @click="handleSelectFile"
              @dragenter.prevent="dragActive = true"
              @dragover.prevent="dragActive = true"
              @dragleave.prevent="dragActive = false"
              @drop.prevent="handleDrop"
            >
              <el-icon :size="48" color="var(--app-primary)"><UploadFilled /></el-icon>
              <p class="upload-zone__title">拖拽图片到此处</p>
              <p class="upload-zone__hint">支持大文件上传，单文件最大 6 GB</p>
              <p v-if="uploadBlockReason" class="upload-zone__hint">{{ uploadBlockReason }}</p>
              <el-button type="primary" class="upload-zone__btn" :disabled="Boolean(uploadBlockReason)" :loading="preparingUpload" @click.stop="handleSelectFile">
                选择文件
              </el-button>
            </div>

            <div v-else class="file-info">
              <div class="file-info__header">
                <el-icon :size="20" color="var(--app-primary)"><Document /></el-icon>
                <div class="file-info__detail">
                  <span class="file-info__name">{{ uploadFile.name }}</span>
                  <span class="file-info__size">{{ uploadFile.sizeText }}</span>
                </div>
              </div>

              <div class="file-info__progress">
                <div class="file-info__status-row">
                  <el-tag
                    :type="uploadFile.phase === 'complete' ? 'success' : uploadFile.phase === 'failed' ? 'danger' : uploadFile.phase === 'paused' ? 'warning' : 'primary'"
                    size="small"
                    effect="light"
                  >
                    {{ uploadFile.phase === 'complete' ? '上传完成' : uploadFile.phase === 'failed' ? '上传失败' : uploadFile.phase === 'paused' ? '已暂停' : '上传中' }}
                  </el-tag>
                  <span class="file-info__percentage">{{ uploadFile.progress }}%</span>
                </div>
                <el-progress
                  :percentage="uploadFile.progress"
                  :status="uploadFile.phase === 'failed' ? 'exception' : uploadFile.phase === 'complete' ? 'success' : undefined"
                  :color="uploadFile.phase === 'complete' ? 'var(--app-success)' : 'var(--app-primary)'"
                  :stroke-width="10"
                />
                <div class="file-info__speed">
                  <span>上传速度：{{ uploadFile.speed }}</span>
                  <span>预计剩余：{{ uploadFile.remaining }}</span>
                </div>
                <el-alert v-if="uploadFile.error" :title="uploadFile.error" type="error" :closable="false" show-icon />
              </div>
            </div>
          </div>
        </div>
      </el-col>

      <!-- Right: Parameters -->
      <el-col :span="12">
        <div class="app-card">
          <div class="app-card__header">医学分析参数</div>
          <div class="app-card__body">
            <el-form v-loading="metadataLoading" label-position="top" size="large">
              <el-form-item label="疾病输入方式">
                <el-radio-group v-model="form.diseaseMode">
                  <el-radio value="preset">从肿瘤类型中选择</el-radio>
                  <el-radio value="manual">手动输入</el-radio>
                </el-radio-group>
              </el-form-item>
              <el-form-item v-if="form.diseaseMode === 'preset'" label="肿瘤类型" required>
                <el-select
                  v-model="form.diseaseCode"
                  filterable
                  placeholder="请选择肿瘤类型"
                  style="width: 100%"
                >
                  <el-option
                    v-for="disease in diseases"
                    :key="disease.code"
                    :label="disease.name_zh"
                    :value="disease.code"
                  />
                </el-select>
              </el-form-item>
              <el-form-item v-else label="疾病名称" required>
                <el-input v-model="form.diseaseName" maxlength="200" placeholder="请输入 Pipeline 使用的疾病名称" />
              </el-form-item>

              <el-form-item label="检测 Panel">
                <el-select
                  v-model="form.panelCode"
                  clearable
                  placeholder="留空则使用后端默认 Panel"
                  style="width: 100%"
                >
                  <el-option
                    v-for="panel in panels"
                    :key="panel.code"
                    :label="panel.display_name + (panel.is_default ? '（默认）' : '')"
                    :value="panel.code"
                  />
                </el-select>
              </el-form-item>

              <el-form-item>
                <el-button
                  type="primary"
                  size="large"
                  :loading="taskPhase === 'creating' || taskPhase === 'processing'"
                  :disabled="!canSubmit"
                  style="width: 100%"
                  @click="handleSubmit"
                >
                  {{ taskPhase === 'processing' ? '空间组学分析中...' : taskPhase === 'creating' ? '创建任务中...' : '提交分析任务' }}
                </el-button>
              </el-form-item>

              <el-form-item v-if="uploadFile">
                <div class="upload-actions">
                  <el-button v-if="uploadFile.phase === 'uploading'" type="warning" :disabled="!uploadFile.uploadId" @click="handlePauseUpload">暂停上传</el-button>
                  <el-button v-if="uploadFile.phase === 'paused'" type="primary" @click="handleResumeUpload">继续上传</el-button>
                  <el-button @click="handleResetUpload">
                    {{ uploadFile.phase === 'uploading' || uploadFile.phase === 'paused' ? '取消上传' : '重新选择文件' }}
                  </el-button>
                </div>
              </el-form-item>
            </el-form>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- Task Status -->
    <div v-if="taskPhase === 'processing'" class="result-section" style="margin-top: 20px">
      <div class="app-card">
        <div class="app-card__body" style="display: flex; align-items: center; gap: 12px">
          <el-icon class="is-loading" :size="24" color="var(--app-primary)"><Loading /></el-icon>
          <div class="task-progress">
            <span>{{ taskStageMessage || '空间组学 Pipeline 正在处理，请稍候……' }}</span>
            <el-progress :percentage="taskProgress" :stroke-width="8" />
          </div>
        </div>
      </div>
    </div>

    <div v-if="taskPhase === 'failed' && taskError" class="result-section" style="margin-top: 20px">
      <el-alert :title="taskError" type="error" :closable="false" show-icon />
    </div>

    <!-- Result Preview -->
    <div v-if="taskPhase === 'succeeded'" class="result-section" style="margin-top: 20px">
      <div class="app-card">
        <div class="app-card__header">处理结果预览</div>
        <div class="app-card__body">
          <div class="result-desc">
            <el-alert type="success" :closable="false" show-icon>
              <template #title>{{ resultText }}</template>
            </el-alert>
            <el-button
              v-if="resultDownloadable"
              type="primary"
              class="result-download"
              @click="handleDownload"
            >
              <el-icon><Download /></el-icon>
              下载 H5AD 结果
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <UploadDetailDialog
      :visible="detailVisible"
      :record="detailRecord"
      :loading="detailLoading"
      @close="detailVisible = false"
    />
  </div>
</template>

<style scoped>
.account-status { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 16px 20px; margin-bottom: 20px; font-size: 14px; }
.account-status p { color: var(--app-text-secondary); line-height: 1.6; }
.account-alert { margin-bottom: 16px; }
.upload-zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 48px 20px;
  border: 2px dashed var(--app-border);
  border-radius: var(--app-radius-lg);
  cursor: pointer;
  transition: all 0.3s;
}

.uploads-card {
  margin-bottom: 20px;
}

.uploads-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.uploads-card__actions { display: flex; align-items: center; gap: 8px; }

.uploads-card__hint {
  margin-top: 4px;
  color: var(--app-text-tertiary);
  font-size: 12px;
  font-weight: 400;
}

.uploads-pagination {
  display: flex;
  justify-content: flex-end;
  padding-top: 16px;
}

.upload-zone:hover {
  border-color: var(--app-primary);
  background-color: var(--el-color-primary-light-9);
}

.upload-zone--active { border-color: var(--app-primary); background-color: var(--el-color-primary-light-9); transform: translateY(-1px); }

.upload-zone__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--app-text-primary);
}

.upload-zone__hint {
  font-size: 12px;
  color: var(--app-text-tertiary);
}

.file-info {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.file-info__header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: var(--app-border-light);
  border-radius: var(--app-radius);
}

.file-info__detail {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.file-info__name {
  font-size: 14px;
  font-weight: 600;
  color: var(--app-text-primary);
}

.file-info__size {
  font-size: 12px;
  color: var(--app-text-secondary);
}

.file-info__status-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.upload-actions { display: flex; width: 100%; gap: 8px; }
.upload-actions .el-button { flex: 1; }

.file-info__percentage {
  font-size: 14px;
  font-weight: 600;
  color: var(--app-text-primary);
}

.file-info__speed {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: var(--app-text-tertiary);
  margin-top: 6px;
}

.result-image__label {
  font-size: 14px;
  font-weight: 600;
  color: var(--app-text-primary);
  margin-bottom: 8px;
}

.result-image__placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 200px;
  background: var(--app-border-light);
  border-radius: var(--app-radius);
  color: var(--app-text-tertiary);
  font-size: 13px;
}

.result-image__placeholder--highlight {
  border: 2px solid var(--app-primary-light);
  background: var(--el-color-primary-light-9);
}

.result-desc {
  margin-top: 16px;
}

.task-progress {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.result-download {
  margin-top: 16px;
}
</style>
