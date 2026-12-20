import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import * as uploadsApi from '@/api/uploads'
import { formatBytes } from '@/utils/status'
import type { UploadResponse } from '@/types/api'

export type UploadPhase = 'uploading' | 'paused' | 'complete' | 'failed'

export interface ActiveUpload {
  file: File | null
  name: string
  size: number
  sizeText: string
  progress: number
  speed: string
  remaining: string
  phase: UploadPhase
  uploadId: string
  contentType: string
  error: string
}

const MB = 1024 * 1024
const GB = 1024 * 1024 * 1024

function preferredChunkSize(fileSize: number) {
  if (fileSize >= 4 * GB) return 32 * MB
  if (fileSize >= GB) return 16 * MB
  return 8 * MB
}

function isAbortError(error: unknown) {
  return error instanceof DOMException && error.name === 'AbortError'
}

export const useUploadsStore = defineStore('uploads', () => {
  const activeUpload = ref<ActiveUpload | null>(null)
  const revision = ref(0)
  let controller: AbortController | null = null
  let intent: 'pause' | 'cancel' | null = null

  const isUploading = computed(() => activeUpload.value?.phase === 'uploading')
  const isPaused = computed(() => activeUpload.value?.phase === 'paused')

  function bumpRevision() {
    revision.value += 1
  }

  function applySession(session: UploadResponse) {
    const active = activeUpload.value
    if (!active || active.uploadId !== session.upload_id) return
    active.name = session.original_filename
    active.progress = Math.round((session.uploaded_bytes / session.total_size) * 100)
    active.phase = session.status === 'paused' ? 'paused' : active.phase
  }

  async function runUpload(file: File, session: UploadResponse) {
    const { chunk_size, total_chunks } = session
    const uploadedChunks = new Set(session.uploaded_chunks)
    let uploadedBytes = session.uploaded_bytes

    try {
      for (let index = 0; index < total_chunks; index += 1) {
        if (intent || !activeUpload.value || activeUpload.value.uploadId !== session.upload_id) return
        if (uploadedChunks.has(index)) continue

        const start = index * chunk_size
        const end = Math.min(start + chunk_size, file.size)
        const blob = file.slice(start, end)
        const startedAt = Date.now()
        controller = new AbortController()
        const result = await uploadsApi.uploadChunk(
          session.upload_id,
          index,
          blob,
          controller.signal,
        )
        controller = null

        const active = activeUpload.value
        if (!active || active.uploadId !== session.upload_id) return
        uploadedBytes = result.uploaded_bytes
        active.progress = Math.round((uploadedBytes / file.size) * 100)
        const elapsed = (Date.now() - startedAt) / 1000
        const speed = blob.size / (elapsed || 0.001)
        const remainingSeconds = speed > 0 ? (file.size - uploadedBytes) / speed : 0
        active.speed = `${formatBytes(Math.round(speed))}/s`
        active.remaining = remainingSeconds > 0
          ? `${Math.max(Math.ceil(remainingSeconds), 1)} 秒`
          : '--'
      }

      if (intent || !activeUpload.value) return
      await uploadsApi.completeUpload(session.upload_id)
      if (!activeUpload.value || activeUpload.value.uploadId !== session.upload_id) return
      activeUpload.value.phase = 'complete'
      activeUpload.value.progress = 100
      activeUpload.value.speed = '0 B/s'
      activeUpload.value.remaining = '--'
      bumpRevision()
    } catch (error) {
      controller = null
      if (intent || isAbortError(error)) return
      if (activeUpload.value?.uploadId === session.upload_id) {
        activeUpload.value.phase = 'failed'
        activeUpload.value.error = error instanceof Error ? error.message : '上传失败'
      }
      bumpRevision()
    }
  }

  async function startNew(file: File, contentType: string) {
    intent = null
    activeUpload.value = {
      file,
      name: file.name,
      size: file.size,
      sizeText: formatBytes(file.size),
      progress: 0,
      speed: '0 B/s',
      remaining: '--',
      phase: 'uploading',
      uploadId: '',
      contentType,
      error: '',
    }

    try {
      const session = await uploadsApi.createUploadSession({
        original_filename: file.name,
        content_type: contentType,
        total_size: file.size,
        chunk_size: preferredChunkSize(file.size),
      })
      if (intent === 'cancel') {
        await uploadsApi.deleteUpload(session.upload_id).catch(() => undefined)
        return
      }
      if (!activeUpload.value) return
      activeUpload.value.uploadId = session.upload_id
      bumpRevision()
      await runUpload(file, session)
    } catch (error) {
      if (intent || isAbortError(error)) return
      if (activeUpload.value) {
        activeUpload.value.phase = 'failed'
        activeUpload.value.error = error instanceof Error ? error.message : '创建上传会话失败'
      }
      bumpRevision()
    }
  }

  async function pause() {
    const active = activeUpload.value
    if (!active || active.phase !== 'uploading' || !active.uploadId) {
      throw new Error('上传会话尚未创建完成')
    }
    intent = 'pause'
    controller?.abort()
    controller = null
    try {
      const session = await uploadsApi.pauseUpload(active.uploadId)
      applySession(session)
      if (activeUpload.value) {
        activeUpload.value.phase = 'paused'
        activeUpload.value.speed = '0 B/s'
        activeUpload.value.remaining = '--'
      }
      bumpRevision()
    } catch (error) {
      intent = null
      if (activeUpload.value) {
        activeUpload.value.phase = 'failed'
        activeUpload.value.error = error instanceof Error ? error.message : '暂停上传失败'
      }
      bumpRevision()
      throw error
    }
  }

  async function resume() {
    const active = activeUpload.value
    if (!active || active.phase !== 'paused' || !active.file) {
      throw new Error('请重新选择原文件后继续上传')
    }
    intent = null
    await uploadsApi.resumeUpload(active.uploadId)
    const session = await uploadsApi.getUpload(active.uploadId)
    active.phase = 'uploading'
    active.error = ''
    applySession(session)
    bumpRevision()
    await runUpload(active.file, session)
  }

  async function resumeExisting(file: File, upload: UploadResponse) {
    intent = null
    if (upload.status === 'paused') await uploadsApi.resumeUpload(upload.upload_id)
    const session = await uploadsApi.getUpload(upload.upload_id)
    activeUpload.value = {
      file,
      name: session.original_filename,
      size: file.size,
      sizeText: formatBytes(file.size),
      progress: Math.round((session.uploaded_bytes / session.total_size) * 100),
      speed: '0 B/s',
      remaining: '--',
      phase: 'uploading',
      uploadId: session.upload_id,
      contentType: session.content_type,
      error: '',
    }
    bumpRevision()
    await runUpload(file, session)
  }

  async function cancel() {
    const uploadId = activeUpload.value?.uploadId
    intent = 'cancel'
    controller?.abort()
    controller = null
    if (uploadId) await uploadsApi.deleteUpload(uploadId)
    activeUpload.value = null
    bumpRevision()
  }

  function selectCompleted(upload: UploadResponse) {
    intent = null
    activeUpload.value = {
      file: null,
      name: upload.original_filename,
      size: upload.total_size,
      sizeText: formatBytes(upload.total_size),
      progress: 100,
      speed: '0 B/s',
      remaining: '--',
      phase: 'complete',
      uploadId: upload.upload_id,
      contentType: upload.content_type,
      error: '',
    }
  }

  function updateName(uploadId: string, name: string) {
    if (activeUpload.value?.uploadId === uploadId) activeUpload.value.name = name
  }

  function clear() {
    if (activeUpload.value?.phase === 'uploading') return
    activeUpload.value = null
  }

  return {
    activeUpload,
    revision,
    isUploading,
    isPaused,
    startNew,
    pause,
    resume,
    resumeExisting,
    cancel,
    selectCompleted,
    updateName,
    clear,
  }
})
