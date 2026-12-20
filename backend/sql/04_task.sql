CREATE TABLE IF NOT EXISTS tasks
(
    id BIGSERIAL PRIMARY KEY,
    task_id VARCHAR(80) NOT NULL UNIQUE,
    user_id BIGINT NOT NULL REFERENCES users(id),
    upload_id BIGINT NOT NULL REFERENCES uploads(id),

    task_type VARCHAR(50) NOT NULL,
    model_name VARCHAR(100),
    status VARCHAR(30) NOT NULL,
    progress INTEGER NOT NULL DEFAULT 0,
    stage VARCHAR(50) NOT NULL DEFAULT 'queued',
    stage_message TEXT,
    parameters JSONB NOT NULL DEFAULT '{}'::jsonb,
    error_message TEXT,
    worker_id VARCHAR(100),
    heartbeat_at TIMESTAMP,
    attempt_count INTEGER NOT NULL DEFAULT 0,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    cancelled_at TIMESTAMP,
    runtime_cleaned_at TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_tasks_task_id
ON tasks(task_id);

CREATE INDEX IF NOT EXISTS idx_tasks_user_id
ON tasks(user_id);

CREATE INDEX IF NOT EXISTS idx_tasks_upload_id
ON tasks(upload_id);

CREATE INDEX IF NOT EXISTS idx_tasks_status
ON tasks(status);

CREATE INDEX IF NOT EXISTS idx_tasks_task_type
ON tasks(task_type);

CREATE INDEX IF NOT EXISTS idx_tasks_worker_id
ON tasks(worker_id);

CREATE INDEX IF NOT EXISTS idx_tasks_user_status
ON tasks(user_id, status);

CREATE INDEX IF NOT EXISTS idx_tasks_created_at
ON tasks(created_at);

-- 兼容旧版 tasks 表；仅在首次补充进度阶段字段时回填历史数据，
-- 避免重复执行本脚本覆盖正在运行任务的最新阶段信息。
DO $$
DECLARE
    needs_stage_migration BOOLEAN;
    needs_stage_message_migration BOOLEAN;
BEGIN
    SELECT NOT EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'tasks'
          AND column_name = 'stage'
    ) INTO needs_stage_migration;

    SELECT NOT EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'tasks'
          AND column_name = 'stage_message'
    ) INTO needs_stage_message_migration;

    ALTER TABLE tasks
    ADD COLUMN IF NOT EXISTS stage VARCHAR(50) NOT NULL DEFAULT 'queued';

    ALTER TABLE tasks
    ADD COLUMN IF NOT EXISTS stage_message TEXT;

    ALTER TABLE tasks
    ADD COLUMN IF NOT EXISTS heartbeat_at TIMESTAMP;

    ALTER TABLE tasks
    ADD COLUMN IF NOT EXISTS attempt_count INTEGER NOT NULL DEFAULT 0;

    ALTER TABLE tasks
    ADD COLUMN IF NOT EXISTS runtime_cleaned_at TIMESTAMP;

    IF needs_stage_migration OR needs_stage_message_migration THEN
        UPDATE tasks
        SET
            stage = CASE status
                WHEN 'queued' THEN 'queued'
                WHEN 'running' THEN 'preparing_input'
                WHEN 'succeeded' THEN 'completed'
                WHEN 'failed' THEN 'failed'
                WHEN 'cancelled' THEN 'cancelled'
                ELSE 'queued'
            END,
            stage_message = CASE status
                WHEN 'queued' THEN '任务已创建，等待计算节点领取'
                WHEN 'running' THEN '任务正在处理中'
                WHEN 'succeeded' THEN '分析完成，结果可下载'
                WHEN 'failed' THEN COALESCE(error_message, '任务执行失败')
                WHEN 'cancelled' THEN '任务已取消'
                ELSE stage_message
            END;
    END IF;
END
$$;

CREATE INDEX IF NOT EXISTS idx_tasks_heartbeat_at
ON tasks(heartbeat_at);

CREATE INDEX IF NOT EXISTS idx_tasks_failed_runtime_cleanup
ON tasks(finished_at)
WHERE status = 'failed' AND runtime_cleaned_at IS NULL;
