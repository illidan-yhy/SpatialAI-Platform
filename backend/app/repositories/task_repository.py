from datetime import datetime
from datetime import timedelta
from collections.abc import Callable

from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.task import Task
from app.models.task import TaskStatus


class TaskRepository:

    @staticmethod
    def claim_failed_runtime_cleanup(
            db: Session,
            cutoff: datetime,
            excluded_ids: set[int] | None = None,
    ) -> Task | None:
        statement = select(Task).where(
            Task.status == TaskStatus.FAILED,
            Task.finished_at.is_not(None),
            Task.finished_at <= cutoff,
            Task.runtime_cleaned_at.is_(None),
        )
        if excluded_ids:
            statement = statement.where(Task.id.not_in(sorted(excluded_ids)))
        statement = (
            statement.order_by(Task.finished_at.asc(), Task.id.asc())
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        return db.scalar(statement)

    @staticmethod
    def mark_runtime_cleaned(
            db: Session,
            task: Task,
            cleaned_at: datetime,
    ) -> None:
        task.runtime_cleaned_at = cleaned_at
        db.add(task)

    @staticmethod
    def count_active_by_user(db: Session, user_id: int) -> int:
        statement = select(func.count()).select_from(Task).where(
            Task.user_id == user_id,
            Task.status.in_([TaskStatus.QUEUED, TaskStatus.RUNNING]),
        )
        return db.scalar(statement) or 0

    @staticmethod
    def create(
            db: Session,
            task: Task,
    ) -> Task:
        db.add(task)
        db.commit()
        db.refresh(task)
        return task

    @staticmethod
    def update(
            db: Session,
            task: Task,
    ) -> Task:
        task.updated_at = datetime.now()
        db.add(task)
        db.commit()
        db.refresh(task)
        return task

    @staticmethod
    def get_by_id(
            db: Session,
            task_id: int,
    ) -> Task | None:
        statement = select(Task).where(
            Task.id == task_id,
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_task_id(
            db: Session,
            task_id: str,
    ) -> Task | None:
        statement = select(Task).where(
            Task.task_id == task_id,
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_task_id_and_user_id(
            db: Session,
            task_id: str,
            user_id: int,
    ) -> Task | None:
        statement = select(Task).where(
            Task.task_id == task_id,
            Task.user_id == user_id,
        )
        return db.scalar(statement)

    @staticmethod
    def get_running_by_id_and_worker(
            db: Session,
            task_id: int,
            worker_id: str,
    ) -> Task | None:
        statement = select(Task).where(
            Task.id == task_id,
            Task.worker_id == worker_id,
            Task.status == TaskStatus.RUNNING,
        )
        return db.scalar(statement)

    @staticmethod
    def update_progress(
            db: Session,
            task: Task,
            progress: int,
    ) -> Task:
        task.progress = min(max(progress, 0), 100)
        return TaskRepository.update(db, task)

    @staticmethod
    def update_stage(
            db: Session,
            task: Task,
            progress: int,
            stage: str,
            message: str | None = None,
    ) -> Task:
        task.progress = min(max(progress, 0), 100)
        task.stage = stage
        task.stage_message = message
        return TaskRepository.update(db, task)

    @staticmethod
    def get_latest_by_upload_and_user(
            db: Session,
            upload_db_id: int,
            user_id: int,
    ) -> Task | None:
        statement = select(Task).where(
            Task.upload_id == upload_db_id,
            Task.user_id == user_id,
        ).order_by(Task.created_at.desc()).limit(1)
        return db.scalar(statement)

    @staticmethod
    def has_active_by_upload(db: Session, upload_db_id: int) -> bool:
        statement = select(func.count()).select_from(Task).where(
            Task.upload_id == upload_db_id,
            Task.status.in_([TaskStatus.QUEUED, TaskStatus.RUNNING]),
        )
        return bool(db.scalar(statement))

    @staticmethod
    def list_all(
            db: Session,
            page: int,
            page_size: int,
            status_filter: str | None = None,
            user_id: int | None = None,
    ) -> list[Task]:
        statement = select(Task)
        if status_filter:
            statement = statement.where(Task.status == status_filter)
        if user_id is not None:
            statement = statement.where(Task.user_id == user_id)
        statement = statement.order_by(Task.created_at.desc()).offset(
            (page - 1) * page_size
        ).limit(page_size)
        return list(db.scalars(statement).all())

    @staticmethod
    def count_all(
            db: Session,
            status_filter: str | None = None,
            user_id: int | None = None,
    ) -> int:
        statement = select(func.count()).select_from(Task)
        if status_filter:
            statement = statement.where(Task.status == status_filter)
        if user_id is not None:
            statement = statement.where(Task.user_id == user_id)
        return db.scalar(statement) or 0

    @staticmethod
    def list_by_user(
            db: Session,
            user_id: int,
            page: int,
            page_size: int,
            status: str | None = None,
            upload_db_id: int | None = None,
    ) -> list[Task]:
        statement = select(Task).where(
            Task.user_id == user_id,
        )

        if status:
            statement = statement.where(
                Task.status == status,
            )

        if upload_db_id is not None:
            statement = statement.where(
                Task.upload_id == upload_db_id,
            )

        statement = statement.order_by(
            Task.created_at.desc(),
        ).offset(
            (page - 1) * page_size,
        ).limit(
            page_size,
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def count_by_user(
            db: Session,
            user_id: int,
            status: str | None = None,
            upload_db_id: int | None = None,
    ) -> int:
        statement = select(func.count()).select_from(Task).where(
            Task.user_id == user_id,
        )

        if status:
            statement = statement.where(
                Task.status == status,
            )

        if upload_db_id is not None:
            statement = statement.where(
                Task.upload_id == upload_db_id,
            )

        return db.scalar(statement) or 0

    @staticmethod
    def claim_one_queued(
            db: Session,
            worker_id: str,
    ) -> Task | None:
        statement = select(Task).where(
            Task.status == TaskStatus.QUEUED,
        ).order_by(
            Task.created_at.asc(),
        ).with_for_update(
            skip_locked=True,
        ).limit(1)

        task = db.scalar(statement)
        if task is None:
            return None

        now = datetime.now()
        task.status = TaskStatus.RUNNING
        task.stage = "preparing_input"
        task.stage_message = "计算节点已领取任务，正在准备输入文件"
        task.worker_id = worker_id
        task.started_at = now
        task.heartbeat_at = now
        task.attempt_count = (task.attempt_count or 0) + 1
        task.updated_at = now
        db.add(task)
        db.commit()
        db.refresh(task)
        return task

    @staticmethod
    def touch_heartbeat(
            db: Session,
            task_id: int,
            worker_id: str,
    ) -> bool:
        task = TaskRepository.get_running_by_id_and_worker(
            db,
            task_id,
            worker_id,
        )
        if task is None:
            return False
        task.heartbeat_at = datetime.now()
        db.add(task)
        db.commit()
        return True

    @staticmethod
    def recover_stale_running(
            db: Session,
            timeout_seconds: int,
            max_attempts: int,
            on_final_failure: Callable[[Session, Task], None] | None = None,
    ) -> tuple[int, int]:
        now = datetime.now()
        cutoff = now - timedelta(seconds=max(timeout_seconds, 1))
        statement = select(Task).where(
            Task.status == TaskStatus.RUNNING,
            or_(
                Task.heartbeat_at < cutoff,
                (
                    Task.heartbeat_at.is_(None)
                    & (Task.updated_at < cutoff)
                ),
            ),
        ).with_for_update(skip_locked=True)

        recovered = 0
        failed = 0
        for task in db.scalars(statement).all():
            attempts = task.attempt_count or 0
            task.heartbeat_at = None
            task.worker_id = None
            task.updated_at = now
            if attempts >= max(max_attempts, 1):
                task.status = TaskStatus.FAILED
                task.stage = "failed"
                task.stage_message = "Worker多次异常退出，任务已停止重试"
                task.error_message = task.stage_message
                task.finished_at = now
                if on_final_failure:
                    on_final_failure(db, task)
                failed += 1
            else:
                task.status = TaskStatus.QUEUED
                task.progress = 0
                task.stage = "queued"
                task.stage_message = "检测到Worker异常退出，任务已重新排队"
                task.error_message = None
                task.finished_at = None
                recovered += 1
            db.add(task)

        if recovered or failed:
            db.commit()
        return recovered, failed

    @staticmethod
    def mark_running(
            db: Session,
            task: Task,
            worker_id: str | None = None,
    ) -> Task:
        task.status = TaskStatus.RUNNING
        task.stage = "preparing_input"
        task.stage_message = "计算节点已领取任务，正在准备输入文件"
        task.worker_id = worker_id or task.worker_id
        task.started_at = task.started_at or datetime.now()
        task.heartbeat_at = datetime.now()
        return TaskRepository.update(db, task)

    @staticmethod
    def mark_succeeded(
            db: Session,
            task: Task,
    ) -> Task:
        task.status = TaskStatus.SUCCEEDED
        task.progress = 100
        task.stage = "completed"
        task.stage_message = "分析完成，结果可下载"
        task.error_message = None
        task.finished_at = datetime.now()
        task.heartbeat_at = None
        return TaskRepository.update(db, task)

    @staticmethod
    def mark_failed(
            db: Session,
            task: Task,
            error_message: str,
    ) -> Task:
        task.status = TaskStatus.FAILED
        task.stage = "failed"
        task.stage_message = error_message
        task.error_message = error_message
        task.finished_at = datetime.now()
        task.heartbeat_at = None
        return TaskRepository.update(db, task)

    @staticmethod
    def mark_cancelled(
            db: Session,
            task: Task,
    ) -> Task:
        now = datetime.now()
        task.status = TaskStatus.CANCELLED
        task.stage = "cancelled"
        task.stage_message = "任务已取消"
        task.cancelled_at = now
        task.finished_at = now
        task.heartbeat_at = None
        return TaskRepository.update(db, task)
