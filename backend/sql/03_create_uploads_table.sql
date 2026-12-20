CREATE TABLE IF NOT EXISTS uploads
(
    id BIGSERIAL PRIMARY KEY,
    upload_id VARCHAR(80) NOT NULL UNIQUE,
    user_id BIGINT NOT NULL REFERENCES users(id),

    original_filename VARCHAR(500) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    content_type VARCHAR(100) NOT NULL,
    file_ext VARCHAR(20),

    total_size BIGINT NOT NULL,
    chunk_size BIGINT NOT NULL,
    total_chunks INTEGER NOT NULL,

    uploaded_chunks JSONB NOT NULL DEFAULT '[]'::jsonb,
    uploaded_bytes BIGINT NOT NULL DEFAULT 0,

    sha256 VARCHAR(64),
    computed_sha256 VARCHAR(64),

    status VARCHAR(30) NOT NULL,
    temp_dir VARCHAR(1000) NOT NULL,
    final_path VARCHAR(1000),
    thumbnail_path VARCHAR(1000),
    error_message TEXT,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    deleted_at TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_uploads_upload_id
ON uploads(upload_id);

CREATE INDEX IF NOT EXISTS idx_uploads_user_id
ON uploads(user_id);

CREATE INDEX IF NOT EXISTS idx_uploads_status
ON uploads(status);

CREATE INDEX IF NOT EXISTS idx_uploads_user_status
ON uploads(user_id, status);

CREATE INDEX IF NOT EXISTS idx_uploads_created_at
ON uploads(created_at);

-- 兼容已创建但尚未包含缩略图字段的 uploads 表。
ALTER TABLE uploads
ADD COLUMN IF NOT EXISTS thumbnail_path VARCHAR(1000);
