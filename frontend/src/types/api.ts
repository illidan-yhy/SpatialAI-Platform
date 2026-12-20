export interface ApiResponse<T> {
  code: number
  message: string
  data: T
}

export interface PageData<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface LoginResponse {
  access_token: string
  token_type: 'bearer'
}

export interface CaptchaResponse {
  captcha_id: string
  image_base64: string
  expires_in: number
}

export interface HealthResponse {
  status: string
  app_name: string
  version: string
}

export interface DiseaseOption {
  code: string
  name_zh: string
  canonical_name: string
}

export interface PanelOption {
  code: string
  display_name: string
  canonical_name: string
  is_default: boolean
}

export interface UserResponse {
  id: number
  username: string
  nickname: string | null
  email: string | null
  avatar: string | null
  is_active: boolean
  is_admin: boolean
  last_login: string | null
  created_at: string
}

export type UploadStatus = 'created' | 'uploading' | 'paused' | 'completed' | 'failed' | 'deleted'

export interface UploadResponse {
  upload_id: string
  original_filename: string
  content_type: string
  total_size: number
  chunk_size: number
  total_chunks: number
  uploaded_chunks: number[]
  uploaded_chunks_count: number
  uploaded_bytes: number
  sha256: string | null
  computed_sha256: string | null
  status: UploadStatus
  error_message: string | null
  created_at: string
  updated_at: string
  completed_at: string | null
  deleted_at: string | null
}

export interface AdminUploadResponse extends UploadResponse {
  user_id: number
  username: string
}

export interface UploadChunkResponse {
  upload_id: string
  chunk_index: number
  uploaded_chunks: number[]
  uploaded_chunks_count: number
  uploaded_bytes: number
  status: UploadStatus
}

export interface UploadCompleteResponse {
  upload_id: string
  status: UploadStatus
  total_size: number
  uploaded_bytes: number
  sha256: string | null
  computed_sha256: string
  completed_at: string | null
}

export type TaskStatus = 'queued' | 'running' | 'succeeded' | 'failed' | 'cancelled'

export type TaskStage =
  | 'queued'
  | 'preparing_input'
  | 'image_preprocessing'
  | 'model_inference'
  | 'result_building'
  | 'output_generated'
  | 'uploading_artifacts'
  | 'saving_result'
  | 'completed'
  | 'failed'
  | 'cancelled'

export interface TaskResponse {
  task_id: string
  upload_id: string
  original_filename: string | null
  task_type: string
  model_name: string | null
  status: TaskStatus
  progress: number
  stage: TaskStage
  stage_message: string | null
  parameters: Record<string, unknown>
  error_message: string | null
  worker_id: string | null
  attempt_count: number
  created_at: string
  updated_at: string
  started_at: string | null
  finished_at: string | null
  cancelled_at: string | null
}

export interface AdminTaskResponse extends TaskResponse {
  user_id: number
  username: string
}

export interface WorkflowProgressResponse {
  upload_id: string
  overall_progress: number
  stage: string
  stage_label: string
  message: string
  upload_status: UploadStatus
  upload_progress: number
  task_id: string | null
  task_status: TaskStatus | null
  task_progress: number | null
  result_id: string | null
  downloadable: boolean
  download_url: string | null
}

export type ResultStatus = 'generated' | 'deleted'

export interface ResultResponse {
  result_id: string
  task_id: string
  upload_id: string
  result_name: string | null
  result_type: string
  status: ResultStatus
  result_json: Record<string, unknown> | null
  has_artifact: boolean
  file_size: number | null
  mime_type: string | null
  error_message: string | null
  created_at: string
  updated_at: string
  deleted_at: string | null
}

export interface ResultDownloadLinkResponse {
  download_url: string
  expires_in: number
}

export interface WalletResponse {
  wallet_id: string
  user_id: number
  available_points: number
  frozen_points: number
  total_recharged_points: number
  total_bonus_points: number
  total_consumed_points: number
  created_at: string
  updated_at: string
}

export interface WalletTransactionResponse {
  transaction_id: string
  transaction_type: string
  available_delta: number
  frozen_delta: number
  available_after: number
  frozen_after: number
  description: string | null
  created_at: string
}
