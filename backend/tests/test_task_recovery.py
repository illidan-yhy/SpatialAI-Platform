from datetime import datetime
from datetime import timedelta
from types import SimpleNamespace
from unittest import TestCase

from app.models.task import TaskStatus
from app.repositories.task_repository import TaskRepository


class _ScalarResult:
    def __init__(self, tasks: list[SimpleNamespace]) -> None:
        self._tasks = tasks

    def all(self) -> list[SimpleNamespace]:
        return self._tasks


class _FakeSession:
    def __init__(self, tasks: list[SimpleNamespace]) -> None:
        self._tasks = tasks
        self.added: list[SimpleNamespace] = []
        self.commits = 0

    def scalars(self, statement: object) -> _ScalarResult:
        return _ScalarResult(self._tasks)

    def add(self, task: SimpleNamespace) -> None:
        self.added.append(task)

    def commit(self) -> None:
        self.commits += 1


def _running_task(attempt_count: int) -> SimpleNamespace:
    stale_at = datetime.now() - timedelta(hours=1)
    return SimpleNamespace(
        status=TaskStatus.RUNNING,
        heartbeat_at=stale_at,
        updated_at=stale_at,
        worker_id="dead-worker",
        attempt_count=attempt_count,
        stage="model_inference",
        stage_message="running",
        error_message=None,
        finished_at=None,
        progress=75,
    )


class TaskRecoveryTest(TestCase):
    def test_stale_task_is_requeued_before_attempt_limit(self) -> None:
        task = _running_task(attempt_count=1)
        db = _FakeSession([task])

        recovered, failed = TaskRepository.recover_stale_running(
            db, 1800, 3
        )

        self.assertEqual((recovered, failed), (1, 0))
        self.assertEqual(task.status, TaskStatus.QUEUED)
        self.assertIsNone(task.worker_id)
        self.assertIsNone(task.heartbeat_at)
        self.assertIsNone(task.finished_at)
        self.assertEqual(task.progress, 0)
        self.assertEqual(db.commits, 1)

    def test_stale_task_fails_at_attempt_limit(self) -> None:
        task = _running_task(attempt_count=3)
        db = _FakeSession([task])

        recovered, failed = TaskRepository.recover_stale_running(
            db, 1800, 3
        )

        self.assertEqual((recovered, failed), (0, 1))
        self.assertEqual(task.status, TaskStatus.FAILED)
        self.assertIsNotNone(task.finished_at)
        self.assertIn("停止重试", task.error_message)
        self.assertEqual(db.commits, 1)
