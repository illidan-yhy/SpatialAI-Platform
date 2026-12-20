import logging
import time
import shutil
import threading
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.task import TaskStatus
from app.models.upload import UploadStatus
from app.repositories.task_repository import TaskRepository
from app.repositories.upload_repository import UploadRepository
from app.services.pipeline_registry import PipelineRegistry
from app.services.result_service import ResultService
from app.services.task_runtime_storage_service import TaskRuntimeStorageService
from app.services.wallet_service import WalletService


logger = logging.getLogger(__name__)


@dataclass
class WorkerRunResult:
    claimed: bool
    task_id: str | None = None
    status: str | None = None
    message: str = ""


class TaskWorkerService:

    @staticmethod
    def run_once(worker_id: str) -> WorkerRunResult:
        task_db_id = None
        task_public_id = None
        heartbeat_stop: threading.Event | None = None
        heartbeat_thread: threading.Thread | None = None
        try:
            with SessionLocal() as db:
                recovered, failed = TaskRepository.recover_stale_running(
                    db,
                    settings.worker_task_timeout_seconds,
                    settings.worker_max_attempts,
                    on_final_failure=lambda session, stale_task: (
                        WalletService.refund_for_task(
                            session,
                            stale_task,
                            "Worker多次异常退出，任务已停止重试",
                        )
                    ),
                )
                if recovered or failed:
                    logger.warning(
                        "回收过期任务: requeued=%s failed=%s",
                        recovered,
                        failed,
                    )
                task = TaskRepository.claim_one_queued(db, worker_id)
                if task is None:
                    return WorkerRunResult(
                        claimed=False,
                        message="没有待处理任务",
                    )
                task_db_id = task.id
                task_public_id = task.task_id

            heartbeat_stop, heartbeat_thread = (
                TaskWorkerService._start_heartbeat(
                    task_db_id,
                    worker_id,
                )
            )

            with SessionLocal() as db:
                task = TaskRepository.get_running_by_id_and_worker(
                    db,
                    task_db_id,
                    worker_id,
                )
                if task is None:
                    raise RuntimeError("任务已不属于当前 worker 或状态已变化")
                upload = UploadRepository.get_by_id(db, task.upload_id)
                if upload is None:
                    raise RuntimeError("上传记录不存在，无法执行推理")
                if upload.status != UploadStatus.COMPLETED:
                    raise RuntimeError("上传文件尚未完成，无法执行推理")
                if not upload.final_path:
                    raise RuntimeError("上传文件路径为空，无法执行推理")
                TaskRepository.update_stage(
                    db,
                    task,
                    15,
                    "preparing_input",
                    "计算节点已领取任务，正在准备输入文件",
                )
                db.refresh(upload)
                db.expunge(task)
                db.expunge(upload)
                task_snapshot = task
                upload_snapshot = upload

            parameters = task_snapshot.parameters or {}
            pipeline_name = str(parameters.get("pipeline_name") or "")
            executor = PipelineRegistry.resolve(
                task_snapshot.task_type,
                pipeline_name,
            )
            # Remove input/intermediate files left by an earlier interrupted
            # attempt before materializing this attempt's input again.
            if not TaskWorkerService._cleanup_task_runtime(task_public_id):
                raise RuntimeError("无法清理上次任务运行目录")
            execution_result = executor.run(
                task_snapshot,
                upload_snapshot,
                progress_callback=lambda progress, stage, message: (
                    TaskWorkerService._update_task_stage(
                        task_db_id,
                        worker_id,
                        progress,
                        stage,
                        message,
                    )
                ),
            )

            with SessionLocal() as db:
                task = TaskRepository.get_running_by_id_and_worker(
                    db,
                    task_db_id,
                    worker_id,
                )
                if task is None:
                    raise RuntimeError("任务完成前状态已变化")
                TaskRepository.update_stage(
                    db,
                    task,
                    96,
                    "saving_result",
                    "正在登记分析结果并生成下载信息",
                )
                ResultService.create_pipeline_result(
                    db,
                    task,
                    execution_result,
                )
                for cleanup_path in execution_result.local_files_to_cleanup:
                    if cleanup_path.exists() and cleanup_path.is_dir():
                        shutil.rmtree(cleanup_path, ignore_errors=True)
                return WorkerRunResult(
                    claimed=True,
                    task_id=task_public_id,
                    status=TaskStatus.SUCCEEDED,
                    message="任务处理成功",
                )
        except Exception as exc:
            message = TaskWorkerService._short_error(str(exc))
            if task_db_id is not None:
                try:
                    TaskWorkerService._mark_task_failed(
                        task_db_id,
                        worker_id,
                        message,
                    )
                except Exception:
                    logger.exception(
                        "任务失败状态写入异常: task_id=%s",
                        task_public_id,
                    )
            return WorkerRunResult(
                claimed=task_db_id is not None,
                task_id=task_public_id,
                status=TaskStatus.FAILED,
                message=message,
            )
        finally:
            TaskWorkerService._stop_heartbeat(
                heartbeat_stop,
                heartbeat_thread,
            )

    @staticmethod
    def run_forever(
            worker_id: str,
            poll_interval: float | None = None,
            max_tasks: int | None = None,
    ) -> None:
        poll_interval = (
            poll_interval
            if poll_interval is not None
            else settings.worker_poll_interval_seconds
        )
        processed = 0
        while True:
            result = TaskWorkerService.run_once(worker_id)
            if result.claimed:
                processed += 1
                if max_tasks is not None and processed >= max_tasks:
                    return
                continue
            time.sleep(poll_interval)

    @staticmethod
    def _mark_task_failed(
            task_db_id: int,
            worker_id: str,
            error_message: str,
    ) -> None:
        with SessionLocal() as db:
            task = TaskRepository.get_running_by_id_and_worker(
                db,
                task_db_id,
                worker_id,
            )
            if task is None:
                return
            WalletService.refund_for_task(db, task, error_message)
            TaskRepository.mark_failed(db, task, error_message)

    @staticmethod
    def _cleanup_task_runtime(task_id: str) -> bool:
        """Delete only this task's disposable worker-side runtime directory."""
        try:
            task_root = TaskRuntimeStorageService.delete_task_directory(task_id)
            logger.info(
                "已清理任务运行目录: task_id=%s path=%s",
                task_id,
                task_root,
            )
            return True
        except ValueError as exc:
            logger.error("拒绝清理任务运行目录: task_id=%s error=%s", task_id, exc)
            return False
        except Exception:
            # Cleanup failure must not hide the original inference failure.
            logger.exception(
                "清理任务运行目录失败: task_id=%s path=%s",
                task_id,
                settings.pipeline_runtime_root,
            )
            return False

    @staticmethod
    def _update_task_stage(
            task_db_id: int,
            worker_id: str,
            progress: int,
            stage: str,
            message: str,
    ) -> None:
        with SessionLocal() as db:
            task = TaskRepository.get_running_by_id_and_worker(
                db,
                task_db_id,
                worker_id,
            )
            if task is None:
                return
            if task.stage == stage and task.progress >= progress:
                return
            TaskRepository.update_stage(
                db,
                task,
                progress,
                stage,
                message,
            )

    @staticmethod
    def _start_heartbeat(
            task_db_id: int,
            worker_id: str,
    ) -> tuple[threading.Event, threading.Thread]:
        stop_event = threading.Event()
        thread = threading.Thread(
            target=TaskWorkerService._heartbeat_loop,
            args=(stop_event, task_db_id, worker_id),
            name=f"task-heartbeat-{task_db_id}",
            daemon=True,
        )
        thread.start()
        return stop_event, thread

    @staticmethod
    def _stop_heartbeat(
            stop_event: threading.Event | None,
            thread: threading.Thread | None,
    ) -> None:
        if stop_event is None or thread is None:
            return
        stop_event.set()
        thread.join(timeout=5)

    @staticmethod
    def _heartbeat_loop(
            stop_event: threading.Event,
            task_db_id: int,
            worker_id: str,
    ) -> None:
        interval = max(settings.worker_heartbeat_interval_seconds, 1.0)
        while not stop_event.wait(interval):
            try:
                with SessionLocal() as db:
                    still_owned = TaskRepository.touch_heartbeat(
                        db,
                        task_db_id,
                        worker_id,
                    )
                if not still_owned:
                    return
            except Exception:
                logger.exception(
                    "任务心跳写入失败: task_db_id=%s worker_id=%s",
                    task_db_id,
                    worker_id,
                )

    @staticmethod
    def _short_error(message: str) -> str:
        limit = settings.worker_error_message_max_length
        if len(message) <= limit:
            return message
        return message[:limit] + "..."
