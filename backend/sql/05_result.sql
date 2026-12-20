CREATE TABLE IF NOT EXISTS results
(
    id BIGSERIAL PRIMARY KEY,
    result_id VARCHAR(80) NOT NULL UNIQUE,
    task_id BIGINT NOT NULL REFERENCES tasks(id),
    user_id BIGINT NOT NULL REFERENCES users(id),
    upload_id BIGINT NOT NULL REFERENCES uploads(id),

    result_name VARCHAR(255),
    result_type VARCHAR(50) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'generated',
    result_json JSONB,
    artifact_path VARCHAR(1000),
    file_size BIGINT,
    mime_type VARCHAR(100),
    error_message TEXT,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_results_result_id
ON results(result_id);

CREATE INDEX IF NOT EXISTS idx_results_task_id
ON results(task_id);

CREATE INDEX IF NOT EXISTS idx_results_user_id
ON results(user_id);

CREATE INDEX IF NOT EXISTS idx_results_upload_id
ON results(upload_id);

CREATE INDEX IF NOT EXISTS idx_results_status
ON results(status);

CREATE INDEX IF NOT EXISTS idx_results_result_type
ON results(result_type);

CREATE INDEX IF NOT EXISTS idx_results_user_status
ON results(user_id, status);

CREATE INDEX IF NOT EXISTS idx_results_created_at
ON results(created_at);
