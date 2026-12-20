from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # FastAPI
    app_name: str
    app_version: str
    debug: bool
    sql_echo: bool = False
    host: str
    port: int
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # JWT
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Login captcha
    login_captcha_expire_seconds: int = 120
    login_captcha_width: int = 120
    login_captcha_height: int = 44

    # PostgreSQL
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    POSTGRES_DB: str

    # Upload
    upload_root_dir: str = "storage/uploads"
    upload_temp_dir_name: str = "chunks"
    upload_final_dir_name: str = "files"
    upload_default_storage_backend: str = "local"
    upload_max_file_size: int = 6 * 1024 * 1024 * 1024
    upload_default_chunk_size: int = 8 * 1024 * 1024
    upload_min_chunk_size: int = 1 * 1024 * 1024
    upload_max_chunk_size: int = 32 * 1024 * 1024
    upload_allowed_content_types: list[str] = [
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/tiff",
        "image/bmp",
    ]
    upload_allowed_extensions: list[str] = [
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
        ".tif",
        ".tiff",
        ".bmp",
    ]
    # Result storage
    result_root_dir: str = "storage/results"

    # Pipeline runtime
    pipeline_default_name: str = "as_virtual_transcriptomics"
    spatialomics_default_panel_code: str = "xenium_prime_5k_pan_tissue_plus_multi_tissue_cancer"
    pipeline_runtime_root: str = "storage/pipeline_runtime"
    pipeline_python_path: str = ""
    pipeline_script_path: str = ""
    spatialomics_model_path: str = ""
    spatialomics_timeout_seconds: int = 24 * 60 * 60
    spatialomics_gpu_ids: str = "0"
    spatialomics_cellpose_gpu_ids: str = ""

    # Worker
    worker_poll_interval_seconds: float = 2.0
    worker_heartbeat_interval_seconds: float = 10.0
    worker_task_timeout_seconds: int = 1800
    worker_max_attempts: int = 3
    worker_error_message_max_length: int = 2000
    failed_task_runtime_retention_hours: float = 5

    # Per-user concurrency limits (administrators bypass these limits)
    user_max_active_uploads: int = 1
    user_max_active_tasks: int = 1

    # Wallet / billing
    wallet_upload_reservation_hours: int = 24

    # AI / local model
    ai_provider: str = "mock"

    # S3 / MinIO
    s3_endpoint: str = ""
    s3_public_endpoint: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_bucket_name: str = "uploads"
    s3_result_bucket_name: str = "results"
    s3_region: str = ""
    s3_secure: bool = True
    s3_public_secure: bool = True
    s3_presigned_expiry_seconds: int = 3600

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://"
            f"{self.POSTGRES_USER}:"
            f"{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:"
            f"{self.POSTGRES_PORT}/"
            f"{self.POSTGRES_DB}"
        )

    @model_validator(mode="after")
    def validate_worker_lease_settings(self) -> "Settings":
        if self.worker_heartbeat_interval_seconds <= 0:
            raise ValueError("WORKER_HEARTBEAT_INTERVAL_SECONDS 必须大于0")
        if (
                self.worker_task_timeout_seconds
                <= self.worker_heartbeat_interval_seconds
        ):
            raise ValueError(
                "WORKER_TASK_TIMEOUT_SECONDS 必须大于Worker心跳间隔"
            )
        if self.worker_max_attempts <= 0:
            raise ValueError("WORKER_MAX_ATTEMPTS 必须大于0")
        if self.failed_task_runtime_retention_hours <= 0:
            raise ValueError("FAILED_TASK_RUNTIME_RETENTION_HOURS 必须大于0")
        if self.user_max_active_uploads <= 0:
            raise ValueError("USER_MAX_ACTIVE_UPLOADS 必须大于0")
        if self.user_max_active_tasks <= 0:
            raise ValueError("USER_MAX_ACTIVE_TASKS 必须大于0")
        if self.wallet_upload_reservation_hours <= 0:
            raise ValueError("WALLET_UPLOAD_RESERVATION_HOURS 必须大于0")
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
