from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from unittest.mock import MagicMock
from types import SimpleNamespace

from app.models.task import TaskStatus
from app.models.upload import UploadStatus
from app.services.pipeline_executor import PipelineExecutionResult

from app.core.config import settings
from app.services.task_worker_service import TaskWorkerService


class WorkerRuntimeCleanupTest(TestCase):
    def test_retry_clears_old_directory_and_success_clears_new_directory(self) -> None:
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "runtime"
            task_dir = root / "task_test"
            task_dir.mkdir(parents=True)
            (task_dir / "stale.tif").write_bytes(b"old")
            task = SimpleNamespace(
                id=7,
                task_id="task_test",
                upload_id=3,
                task_type="spatial_omics_pipeline",
                parameters={"pipeline_name": "as_virtual_transcriptomics"},
            )
            upload = SimpleNamespace(
                status=UploadStatus.COMPLETED,
                final_path="minio://uploads/sample.tif",
            )
            observed_stale = []

            def succeed_run(*args, **kwargs):
                observed_stale.append((task_dir / "stale.tif").exists())
                task_dir.mkdir()
                (task_dir / "new.tif").write_bytes(b"new")
                return PipelineExecutionResult(
                    result_json={},
                    result_name="result",
                    result_type="spatial_omics",
                    local_files_to_cleanup=[task_dir],
                )

            with (
                patch.object(settings, "pipeline_runtime_root", str(root)),
                patch("app.services.task_worker_service.SessionLocal") as session,
                patch(
                    "app.services.task_worker_service."
                    "TaskRepository.recover_stale_running",
                    return_value=(0, 0),
                ),
                patch(
                    "app.services.task_worker_service."
                    "TaskRepository.claim_one_queued",
                    return_value=task,
                ),
                patch(
                    "app.services.task_worker_service."
                    "TaskRepository.get_running_by_id_and_worker",
                    return_value=task,
                ),
                patch(
                    "app.services.task_worker_service."
                    "UploadRepository.get_by_id",
                    return_value=upload,
                ),
                patch(
                    "app.services.task_worker_service.TaskRepository.update_stage"
                ),
                patch(
                    "app.services.task_worker_service.PipelineRegistry.resolve",
                    return_value=SimpleNamespace(run=succeed_run),
                ),
                patch(
                    "app.services.task_worker_service."
                    "ResultService.create_pipeline_result"
                ),
                patch.object(TaskWorkerService, "_start_heartbeat", return_value=(None, None)),
            ):
                session.return_value.__enter__.return_value = MagicMock()
                result = TaskWorkerService.run_once("worker-test")

            self.assertEqual(result.status, TaskStatus.SUCCEEDED)
            self.assertEqual(observed_stale, [False])
            self.assertFalse(task_dir.exists())

    def test_retry_does_not_run_when_old_directory_cannot_be_cleared(self) -> None:
        task = SimpleNamespace(
            id=7,
            task_id="task_test",
            upload_id=3,
            task_type="spatial_omics_pipeline",
            parameters={"pipeline_name": "as_virtual_transcriptomics"},
        )
        upload = SimpleNamespace(
            status=UploadStatus.COMPLETED,
            final_path="minio://uploads/sample.tif",
        )
        executor = SimpleNamespace(run=MagicMock())
        with (
            patch("app.services.task_worker_service.SessionLocal") as session,
            patch(
                "app.services.task_worker_service."
                "TaskRepository.recover_stale_running",
                return_value=(0, 0),
            ),
            patch(
                "app.services.task_worker_service."
                "TaskRepository.claim_one_queued",
                return_value=task,
            ),
            patch(
                "app.services.task_worker_service."
                "TaskRepository.get_running_by_id_and_worker",
                return_value=task,
            ),
            patch(
                "app.services.task_worker_service."
                "UploadRepository.get_by_id",
                return_value=upload,
            ),
            patch(
                "app.services.task_worker_service.TaskRepository.update_stage"
            ),
            patch(
                "app.services.task_worker_service.PipelineRegistry.resolve",
                return_value=executor,
            ),
            patch.object(TaskWorkerService, "_start_heartbeat", return_value=(None, None)),
            patch.object(TaskWorkerService, "_cleanup_task_runtime", return_value=False),
            patch.object(TaskWorkerService, "_mark_task_failed"),
        ):
            session.return_value.__enter__.return_value = MagicMock()
            result = TaskWorkerService.run_once("worker-test")

        self.assertEqual(result.status, TaskStatus.FAILED)
        executor.run.assert_not_called()

    def test_failed_run_retains_task_runtime_directory(self) -> None:
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "runtime"
            task = SimpleNamespace(
                id=7,
                task_id="task_test",
                upload_id=3,
                task_type="spatial_omics_pipeline",
                parameters={"pipeline_name": "as_virtual_transcriptomics"},
            )
            upload = SimpleNamespace(
                status=UploadStatus.COMPLETED,
                final_path="minio://uploads/sample.tif",
            )

            def fail_run(*args, **kwargs):
                task_dir = root / "task_test"
                task_dir.mkdir(parents=True)
                (task_dir / "input.tif").write_bytes(b"image")
                raise RuntimeError("model failure")

            with (
                patch.object(settings, "pipeline_runtime_root", str(root)),
                patch("app.services.task_worker_service.SessionLocal") as session,
                patch(
                    "app.services.task_worker_service."
                    "TaskRepository.recover_stale_running",
                    return_value=(0, 0),
                ),
                patch(
                    "app.services.task_worker_service."
                    "TaskRepository.claim_one_queued",
                    return_value=task,
                ),
                patch(
                    "app.services.task_worker_service."
                    "TaskRepository.get_running_by_id_and_worker",
                    return_value=task,
                ),
                patch(
                    "app.services.task_worker_service."
                    "UploadRepository.get_by_id",
                    return_value=upload,
                ),
                patch(
                    "app.services.task_worker_service."
                    "TaskRepository.update_stage",
                ),
                patch(
                    "app.services.task_worker_service.PipelineRegistry.resolve",
                    return_value=SimpleNamespace(run=fail_run),
                ),
                patch.object(TaskWorkerService, "_start_heartbeat", return_value=(None, None)),
                patch.object(TaskWorkerService, "_mark_task_failed"),
            ):
                session.return_value.__enter__.return_value = MagicMock()
                result = TaskWorkerService.run_once("worker-test")

            self.assertEqual(result.status, TaskStatus.FAILED)
            self.assertTrue((root / "task_test" / "input.tif").exists())

    def test_cleanup_removes_only_task_runtime_directory(self) -> None:
        with TemporaryDirectory() as temp_dir:
            runtime_root = Path(temp_dir) / "runtime"
            task_root = runtime_root / "task_test"
            task_root.mkdir(parents=True)
            (task_root / "input.tif").write_bytes(b"test")

            with patch.object(
                    settings,
                    "pipeline_runtime_root",
                    str(runtime_root),
            ):
                TaskWorkerService._cleanup_task_runtime("task_test")

            self.assertFalse(task_root.exists())
            self.assertTrue(runtime_root.exists())

    def test_cleanup_rejects_path_outside_runtime_root(self) -> None:
        with TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            runtime_root = base / "runtime"
            runtime_root.mkdir()
            outside = base / "outside"
            outside.mkdir()
            (outside / "keep.txt").write_text("keep", encoding="utf-8")

            with patch.object(
                    settings,
                    "pipeline_runtime_root",
                    str(runtime_root),
            ):
                with self.assertLogs(
                    "app.services.task_worker_service", level="ERROR"
                ):
                    TaskWorkerService._cleanup_task_runtime("../outside")

            self.assertTrue(outside.exists())
            self.assertTrue((outside / "keep.txt").exists())
