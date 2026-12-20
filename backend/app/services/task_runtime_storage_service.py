import re
import shutil
from pathlib import Path

from app.core.config import settings


class TaskRuntimeStorageService:
    """Delete only one disposable worker-side task directory."""

    @staticmethod
    def task_directory(task_id: str) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", task_id):
            raise ValueError(f"非法任务目录标识: {task_id!r}")
        root = Path(settings.pipeline_runtime_root).resolve()
        candidate = root / task_id
        if candidate.is_symlink():
            raise ValueError(f"拒绝清理符号链接任务目录: {candidate}")
        resolved = candidate.resolve()
        if resolved == root or root not in resolved.parents:
            raise ValueError(f"任务目录越界: {resolved}")
        return resolved

    @staticmethod
    def delete_task_directory(task_id: str) -> Path:
        task_dir = TaskRuntimeStorageService.task_directory(task_id)
        if not task_dir.exists():
            return task_dir
        if not task_dir.is_dir():
            raise ValueError(f"任务运行路径不是目录: {task_dir}")
        shutil.rmtree(task_dir)
        return task_dir
