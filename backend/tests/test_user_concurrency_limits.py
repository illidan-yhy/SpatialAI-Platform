from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from fastapi import HTTPException

from app.models.upload import UploadStatus
from app.schemas.task import TaskCreateRequest
from app.schemas.upload import UploadCreateRequest
from app.services.task_service import TaskService
from app.services.upload_service import UploadService


class UserConcurrencyLimitsTest(TestCase):
    def test_regular_user_cannot_create_second_active_upload(self) -> None:
        user = SimpleNamespace(id=2, is_admin=False)
        request = UploadCreateRequest(
            original_filename="sample.tif",
            content_type="image/tiff",
            total_size=1024,
            chunk_size=1024,
        )

        with (
            patch(
                "app.services.upload_service."
                "ConcurrencyRepository.lock_user_activity"
            ),
            patch(
                "app.services.upload_service."
                "UploadRepository.count_active_by_user",
                return_value=1,
            ),
        ):
            with self.assertRaises(HTTPException) as context:
                UploadService.create_upload(SimpleNamespace(), user, request)

        self.assertEqual(context.exception.status_code, 409)

    def test_regular_user_cannot_create_second_active_task(self) -> None:
        user = SimpleNamespace(id=2, is_admin=False)
        upload = SimpleNamespace(id=1, status=UploadStatus.COMPLETED)
        request = TaskCreateRequest(
            upload_id="upl_test",
            parameters={"pipeline_name": "as_virtual_transcriptomics"},
        )

        with (
            patch.object(
                TaskService,
                "_get_user_upload_or_404",
                return_value=upload,
            ),
            patch.object(
                TaskService,
                "_validate_pipeline_parameters",
                return_value={},
            ),
            patch(
                "app.services.task_service."
                "UploadRepository.get_by_id_for_update",
                return_value=upload,
            ),
            patch(
                "app.services.task_service."
                "ConcurrencyRepository.lock_user_activity"
            ),
            patch(
                "app.services.task_service."
                "TaskRepository.count_active_by_user",
                return_value=1,
            ),
        ):
            with self.assertRaises(HTTPException) as context:
                TaskService.create_task(SimpleNamespace(), user, request)

        self.assertEqual(context.exception.status_code, 409)
