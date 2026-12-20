import logging
from datetime import datetime
from datetime import timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.repositories.task_repository import TaskRepository
from app.services.task_runtime_storage_service import TaskRuntimeStorageService


logger = logging.getLogger(__name__)


class TaskRuntimeMaintenanceService:
    @staticmethod
    def run_once(
            db: Session,
            limit: int = 100,
            dry_run: bool = False,
    ) -> int:
        if limit <= 0:
            raise ValueError("limit 必须大于0")
        runtime_root = Path(settings.pipeline_runtime_root).resolve()
        if not runtime_root.is_dir():
            logger.error("任务运行根目录不存在或不是目录: %s", runtime_root)
            return 0
        cutoff = datetime.now() - timedelta(
            hours=settings.failed_task_runtime_retention_hours
        )
        attempted_ids: set[int] = set()
        completed = 0
        while len(attempted_ids) < limit:
            task = TaskRepository.claim_failed_runtime_cleanup(
                db, cutoff, attempted_ids
            )
            if task is None:
                db.rollback()
                break
            attempted_ids.add(task.id)
            try:
                if dry_run:
                    path = TaskRuntimeStorageService.task_directory(
                        task.task_id
                    )
                    logger.info(
                        "待清理失败任务目录: task_id=%s path=%s",
                        task.task_id,
                        path,
                    )
                    completed += 1
                    db.rollback()
                    continue

                path = TaskRuntimeStorageService.delete_task_directory(
                    task.task_id
                )
                TaskRepository.mark_runtime_cleaned(db, task, datetime.now())
                db.commit()
                completed += 1
                logger.info(
                    "已清理失败任务目录: task_id=%s path=%s",
                    task.task_id,
                    path,
                )
            except Exception:
                db.rollback()
                logger.exception(
                    "清理失败任务目录异常，稍后重试: task_id=%s",
                    task.task_id,
                )
        return completed
