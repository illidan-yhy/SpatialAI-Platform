from contextlib import redirect_stderr
from datetime import datetime
from datetime import timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy.dialects import postgresql

from app.core.config import Settings
from app.core.config import settings
from app.repositories.task_repository import TaskRepository


class _CaptureSession:
    def __init__(self, result=None) -> None:
        self.statement = None
        self.result = result
        self.added = []

    def scalar(self, statement):
        self.statement = statement
        return self.result

    def add(self, value):
        self.added.append(value)


class TaskRuntimeRepositoryTest(TestCase):
    def test_claim_query_excludes_non_failed_recent_and_cleaned_tasks(self) -> None:
        db = _CaptureSession()
        cutoff = datetime(2026, 9, 17, 12, 0)

        TaskRepository.claim_failed_runtime_cleanup(db, cutoff, {10})

        compiled = db.statement.compile(
            dialect=postgresql.dialect(),
            compile_kwargs={"literal_binds": True},
        )
        sql = str(compiled)
        self.assertIn("tasks.status = 'failed'", sql)
        self.assertIn("tasks.finished_at <=", sql)
        self.assertIn("tasks.runtime_cleaned_at IS NULL", sql)
        self.assertIn("tasks.id NOT IN (10)", sql)
        self.assertIn("FOR UPDATE SKIP LOCKED", sql)
        self.assertIn("LIMIT 1", sql)

    def test_mark_cleaned_updates_timestamp_without_committing(self) -> None:
        db = _CaptureSession()
        task = SimpleNamespace(runtime_cleaned_at=None)
        cleaned_at = datetime(2026, 9, 17, 12, 0)

        TaskRepository.mark_runtime_cleaned(db, task, cleaned_at)

        self.assertEqual(task.runtime_cleaned_at, cleaned_at)
        self.assertEqual(db.added, [task])

    def test_retention_must_be_positive(self) -> None:
        values = settings.model_dump()
        values["failed_task_runtime_retention_hours"] = 0

        with self.assertRaises(ValueError):
            Settings(**values)


class TaskRuntimeStorageTest(TestCase):
    def test_deletes_entire_task_directory(self) -> None:
        from app.services.task_runtime_storage_service import (
            TaskRuntimeStorageService,
        )

        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "runtime"
            task_dir = root / "task_test"
            nested = task_dir / "input" / "patches"
            nested.mkdir(parents=True)
            (nested / "part.tif").write_bytes(b"image")
            with patch.object(settings, "pipeline_runtime_root", str(root)):
                TaskRuntimeStorageService.delete_task_directory("task_test")
            self.assertFalse(task_dir.exists())
            self.assertTrue(root.exists())

    def test_missing_task_directory_is_success(self) -> None:
        from app.services.task_runtime_storage_service import (
            TaskRuntimeStorageService,
        )

        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "runtime"
            root.mkdir()
            with patch.object(settings, "pipeline_runtime_root", str(root)):
                path = TaskRuntimeStorageService.delete_task_directory("task_test")
            self.assertEqual(path, root / "task_test")

    def test_rejects_traversal_symlink_and_file(self) -> None:
        from app.services.task_runtime_storage_service import (
            TaskRuntimeStorageService,
        )

        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "runtime"
            root.mkdir()
            outside = Path(temp_dir) / "outside"
            outside.mkdir()
            (outside / "keep.txt").write_text("keep", encoding="utf-8")
            file_path = root / "task_file"
            file_path.write_text("keep", encoding="utf-8")
            with patch.object(settings, "pipeline_runtime_root", str(root)):
                for task_id in ("../outside", "..", ".", "", "a/b", "a\\b"):
                    with self.subTest(task_id=task_id):
                        with self.assertRaises(ValueError):
                            TaskRuntimeStorageService.delete_task_directory(task_id)
                with self.assertRaises(ValueError):
                    TaskRuntimeStorageService.delete_task_directory("task_file")
                link = root / "task_link"
                try:
                    link.symlink_to(outside, target_is_directory=True)
                except (OSError, NotImplementedError):
                    pass
                else:
                    with self.assertRaises(ValueError):
                        TaskRuntimeStorageService.delete_task_directory("task_link")
            self.assertTrue((outside / "keep.txt").exists())
            self.assertTrue(file_path.exists())


class _MaintenanceSession:
    def __init__(self, tasks) -> None:
        self.tasks = tasks
        self.added = []
        self.commits = 0
        self.rollbacks = 0

    def add(self, task) -> None:
        self.added.append(task)

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1


def _failed_task(task_id: str, age_hours: int) -> SimpleNamespace:
    return SimpleNamespace(
        id=int(task_id.rsplit("_", 1)[-1]),
        task_id=task_id,
        status="failed",
        finished_at=datetime.now() - timedelta(hours=age_hours),
        runtime_cleaned_at=None,
    )


def _claim_candidate(db, cutoff, excluded_ids=None):
    excluded_ids = excluded_ids or set()
    return next(
        (
            task for task in db.tasks
            if task.status == "failed"
            and task.finished_at <= cutoff
            and task.runtime_cleaned_at is None
            and task.id not in excluded_ids
        ),
        None,
    )


class TaskRuntimeMaintenanceServiceTest(TestCase):
    def test_missing_runtime_root_does_not_mark_task_cleaned(self) -> None:
        from app.services.task_runtime_maintenance_service import (
            TaskRuntimeMaintenanceService,
        )

        task = _failed_task("task_7", 6)
        db = _MaintenanceSession([task])
        with TemporaryDirectory() as temp_dir:
            missing_root = Path(temp_dir) / "not-configured"
            with (
                patch.object(settings, "pipeline_runtime_root", str(missing_root)),
                patch(
                    "app.services.task_runtime_maintenance_service."
                    "TaskRepository.claim_failed_runtime_cleanup",
                    side_effect=_claim_candidate,
                ),
            ):
                with self.assertLogs(
                    "app.services.task_runtime_maintenance_service", level="ERROR"
                ):
                    cleaned = TaskRuntimeMaintenanceService.run_once(db)

        self.assertEqual(cleaned, 0)
        self.assertIsNone(task.runtime_cleaned_at)
        self.assertEqual(db.commits, 0)
        self.assertEqual(db.rollbacks, 0)

    def test_deletes_only_old_failed_directory_then_marks_cleaned(self) -> None:
        from app.services.task_runtime_maintenance_service import (
            TaskRuntimeMaintenanceService,
        )

        recent = _failed_task("task_1", 4)
        old = _failed_task("task_2", 6)
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "runtime"
            for task in (recent, old):
                directory = root / task.task_id
                directory.mkdir(parents=True)
                (directory / "input.tif").write_bytes(b"image")
            db = _MaintenanceSession([recent, old])
            with (
                patch.object(settings, "pipeline_runtime_root", str(root)),
                patch.object(settings, "failed_task_runtime_retention_hours", 5),
                patch(
                    "app.services.task_runtime_maintenance_service."
                    "TaskRepository.claim_failed_runtime_cleanup",
                    side_effect=_claim_candidate,
                ),
            ):
                cleaned = TaskRuntimeMaintenanceService.run_once(db)

            self.assertEqual(cleaned, 1)
            self.assertTrue((root / recent.task_id).exists())
            self.assertFalse((root / old.task_id).exists())
            self.assertIsNone(recent.runtime_cleaned_at)
            self.assertIsNotNone(old.runtime_cleaned_at)
            self.assertEqual(db.commits, 1)

    def test_missing_directory_is_marked_cleaned(self) -> None:
        from app.services.task_runtime_maintenance_service import (
            TaskRuntimeMaintenanceService,
        )

        task = _failed_task("task_3", 6)
        db = _MaintenanceSession([task])
        with (
            TemporaryDirectory() as temp_dir,
            patch.object(settings, "pipeline_runtime_root", temp_dir),
            patch(
                "app.services.task_runtime_maintenance_service."
                "TaskRepository.claim_failed_runtime_cleanup",
                side_effect=_claim_candidate,
            ),
        ):
            cleaned = TaskRuntimeMaintenanceService.run_once(db)
        self.assertEqual(cleaned, 1)
        self.assertIsNotNone(task.runtime_cleaned_at)

    def test_failed_delete_does_not_mark_and_next_task_is_processed(self) -> None:
        from app.services.task_runtime_maintenance_service import (
            TaskRuntimeMaintenanceService,
        )

        broken = _failed_task("task_4", 6)
        healthy = _failed_task("task_5", 6)
        db = _MaintenanceSession([broken, healthy])

        def delete(task_id):
            if task_id == "task_4":
                raise OSError("disk error")
            return Path("runtime") / task_id

        with (
            TemporaryDirectory() as temp_dir,
            patch.object(settings, "pipeline_runtime_root", temp_dir),
            patch(
                "app.services.task_runtime_maintenance_service."
                "TaskRepository.claim_failed_runtime_cleanup",
                side_effect=_claim_candidate,
            ),
            patch(
                "app.services.task_runtime_maintenance_service."
                "TaskRuntimeStorageService.delete_task_directory",
                side_effect=delete,
            ),
        ):
            with self.assertLogs(
                "app.services.task_runtime_maintenance_service", level="ERROR"
            ):
                cleaned = TaskRuntimeMaintenanceService.run_once(db, limit=2)

        self.assertEqual(cleaned, 1)
        self.assertIsNone(broken.runtime_cleaned_at)
        self.assertIsNotNone(healthy.runtime_cleaned_at)
        self.assertEqual(db.rollbacks, 1)
        self.assertEqual(db.commits, 1)

    def test_dry_run_leaves_directory_and_db_unchanged(self) -> None:
        from app.services.task_runtime_maintenance_service import (
            TaskRuntimeMaintenanceService,
        )

        task = _failed_task("task_6", 6)
        db = _MaintenanceSession([task])
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "runtime"
            directory = root / task.task_id
            directory.mkdir(parents=True)
            with (
                patch.object(settings, "pipeline_runtime_root", str(root)),
                patch(
                    "app.services.task_runtime_maintenance_service."
                    "TaskRepository.claim_failed_runtime_cleanup",
                    side_effect=_claim_candidate,
                ),
            ):
                count = TaskRuntimeMaintenanceService.run_once(
                    db, dry_run=True
                )
            self.assertEqual(count, 1)
            self.assertTrue(directory.exists())
            self.assertIsNone(task.runtime_cleaned_at)
            self.assertEqual(db.commits, 0)
            self.assertGreaterEqual(db.rollbacks, 1)


class TaskRuntimeMaintenanceCliTest(TestCase):
    def test_cli_accepts_one_shot_dry_run(self) -> None:
        from app.scripts.task_runtime_maintenance import parse_args

        args = parse_args(["--once", "--dry-run", "--interval", "300", "--limit", "10"])
        self.assertTrue(args.once)
        self.assertTrue(args.dry_run)
        self.assertEqual(args.interval, 300)
        self.assertEqual(args.limit, 10)

    def test_cli_rejects_nonpositive_limit_and_short_interval(self) -> None:
        from app.scripts.task_runtime_maintenance import parse_args

        for argv in (["--limit", "0"], ["--interval", "9"]):
            with self.subTest(argv=argv):
                with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                    parse_args(argv)
