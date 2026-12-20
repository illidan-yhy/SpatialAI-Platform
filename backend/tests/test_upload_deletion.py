from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock
from unittest.mock import patch

from fastapi import HTTPException

from app.models.upload import UploadStatus
from app.core.config import settings
from app.services.admin_monitor_service import AdminMonitorService
from app.schemas.task import TaskCreateRequest
from app.services.local_file_storage_service import LocalFileStorageService
from app.services.task_service import TaskService
from app.services.upload_service import UploadService


def _upload(status: str = UploadStatus.COMPLETED) -> SimpleNamespace:
    now = datetime(2026, 9, 17)
    return SimpleNamespace(
        id=7,
        upload_id="upl_test",
        user_id=2,
        original_filename="sample.tif",
        stored_filename="stored.tif",
        content_type="image/tiff",
        total_size=4,
        chunk_size=4,
        total_chunks=1,
        uploaded_chunks=[0],
        uploaded_bytes=4,
        sha256=None,
        computed_sha256=None,
        status=status,
        final_path="minio://uploads/users/2/uploads/upl_test/stored.tif",
        thumbnail_path="minio://uploads/users/2/uploads/upl_test/thumb.png",
        error_message=None,
        created_at=now,
        updated_at=now,
        completed_at=now,
        deleted_at=None,
    )


class UploadDeletionTest(TestCase):
    def test_local_delete_removes_files_but_keeps_upload_record(self) -> None:
        upload = _upload()
        with TemporaryDirectory() as temp_dir:
            with patch.object(settings, "upload_root_dir", temp_dir):
                final_path = LocalFileStorageService.get_final_path(
                    upload.user_id, upload.upload_id, upload.stored_filename
                )
                final_path.parent.mkdir(parents=True)
                final_path.write_bytes(b"image")
                thumbnail_path = final_path.parent / "thumb.png"
                thumbnail_path.write_bytes(b"thumb")
                chunk_path = LocalFileStorageService.get_chunk_path(
                    upload.upload_id, 0
                )
                chunk_path.parent.mkdir(parents=True)
                chunk_path.write_bytes(b"chunk")
                upload.final_path = str(final_path)
                upload.thumbnail_path = str(thumbnail_path)

                with (
                    patch(
                        "app.services.upload_service."
                        "UploadRepository.get_by_id_for_update",
                        return_value=upload,
                    ),
                    patch(
                        "app.repositories.task_repository."
                        "TaskRepository.has_active_by_upload",
                        return_value=False,
                    ),
                    patch("app.services.upload_service.WalletService.refund_for_upload"),
                    patch(
                        "app.services.upload_service.UploadRepository.update",
                        side_effect=lambda db, record: record,
                    ),
                ):
                    result = UploadService.delete_upload_record(
                        SimpleNamespace(), upload
                    )

                self.assertFalse(final_path.exists())
                self.assertFalse(thumbnail_path.exists())
                self.assertFalse(chunk_path.exists())
                self.assertIs(result, upload)
                self.assertEqual(upload.status, UploadStatus.DELETED)

    def test_admin_delete_uses_same_physical_cleanup_and_keeps_history(self) -> None:
        upload = _upload()
        deleted: list[str] = []
        with (
            patch(
                "app.services.admin_monitor_service."
                "UploadRepository.get_by_upload_id",
                return_value=upload,
            ),
            patch(
                "app.services.admin_monitor_service.UserRepository.get_by_id",
                return_value=SimpleNamespace(username="owner"),
            ),
            patch(
                "app.services.upload_service."
                "UploadRepository.get_by_id_for_update",
                return_value=upload,
            ),
            patch(
                "app.repositories.task_repository."
                "TaskRepository.has_active_by_upload",
                return_value=False,
            ),
            patch(
                "app.services.upload_service.ObjectStorageService.delete",
                side_effect=deleted.append,
            ),
            patch("app.services.upload_service.LocalFileStorageService.get_final_path", return_value=Path("staging.tif")),
            patch("app.services.upload_service.LocalFileStorageService.delete_file"),
            patch("app.services.upload_service.LocalFileStorageService.delete_chunks"),
            patch("app.services.upload_service.WalletService.refund_for_upload"),
            patch(
                "app.services.upload_service.UploadRepository.update",
                side_effect=lambda db, record: record,
            ),
        ):
            response = AdminMonitorService.delete_upload(SimpleNamespace(), "upl_test")

        self.assertEqual(response.status, UploadStatus.DELETED)
        self.assertEqual(response.username, "owner")
        self.assertEqual(deleted, [upload.final_path, upload.thumbnail_path])
        self.assertEqual(upload.id, 7)

    def test_delete_removes_minio_and_staging_file_after_incomplete_commit(self) -> None:
        upload = _upload(UploadStatus.FAILED)
        upload.final_path = None
        upload.thumbnail_path = None
        expected_uri = (
            "minio://uploads/users/2/uploads/upl_test/stored.tif"
        )
        with (
            patch.object(settings, "s3_bucket_name", "uploads"),
            patch(
                "app.services.upload_service."
                "UploadRepository.get_by_id_for_update",
                return_value=upload,
            ),
            patch(
                "app.repositories.task_repository."
                "TaskRepository.has_active_by_upload",
                return_value=False,
            ),
            patch(
                "app.services.upload_service.ObjectStorageService.uses_minio",
                return_value=True,
            ),
            patch(
                "app.services.upload_service.ObjectStorageService.delete"
            ) as delete_object,
            patch(
                "app.services.upload_service.LocalFileStorageService.get_final_path",
                return_value=Path("staging.tif"),
            ),
            patch(
                "app.services.upload_service.LocalFileStorageService.delete_file"
            ) as delete_local,
            patch("app.services.upload_service.LocalFileStorageService.delete_chunks"),
            patch("app.services.upload_service.WalletService.refund_for_upload"),
            patch(
                "app.services.upload_service.UploadRepository.update",
                side_effect=lambda db, record: record,
            ),
        ):
            UploadService.delete_upload_record(SimpleNamespace(), upload)

        delete_object.assert_called_once_with(expected_uri)
        delete_local.assert_any_call("staging.tif")

    def test_chunk_upload_rejects_record_deleted_while_waiting_for_lock(self) -> None:
        loaded = _upload(UploadStatus.CREATED)
        loaded.uploaded_chunks = []
        locked = _upload(UploadStatus.DELETED)
        user = SimpleNamespace(id=2)
        with (
            patch.object(
                UploadService, "_get_user_upload_or_404", return_value=loaded
            ),
            patch(
                "app.services.upload_service."
                "UploadRepository.get_by_id_for_update",
                return_value=locked,
            ),
            patch(
                "app.services.upload_service."
                "LocalFileStorageService.save_chunk",
                return_value=4,
            ) as save_chunk,
        ):
            with self.assertRaises(HTTPException) as error:
                UploadService.upload_chunk(
                    MagicMock(), user, "upl_test", 0, SimpleNamespace()
                )
        self.assertEqual(error.exception.status_code, 409)
        save_chunk.assert_not_called()

    def test_complete_upload_rejects_record_deleted_while_waiting_for_lock(self) -> None:
        loaded = _upload(UploadStatus.UPLOADING)
        locked = _upload(UploadStatus.DELETED)
        user = SimpleNamespace(id=2)
        with (
            patch.object(
                UploadService, "_get_user_upload_or_404", return_value=loaded
            ),
            patch(
                "app.services.upload_service."
                "UploadRepository.get_by_id_for_update",
                return_value=locked,
            ),
            patch.object(UploadService, "_missing_chunks", return_value=[]),
            patch(
                "app.services.upload_service."
                "LocalFileStorageService.merge_chunks",
                return_value=(Path("final.tif"), "a" * 64),
            ) as merge_chunks,
            patch(
                "app.services.upload_service.ObjectStorageService.uses_minio",
                return_value=False,
            ),
            patch("app.services.upload_service.WalletService.extend_reservation_after_upload"),
            patch("app.services.upload_service.UploadRepository.update"),
            patch("app.services.upload_service.LocalFileStorageService.delete_chunks"),
        ):
            with self.assertRaises(HTTPException) as error:
                UploadService.complete_upload(MagicMock(), user, "upl_test")
        self.assertEqual(error.exception.status_code, 409)
        merge_chunks.assert_not_called()

    def test_local_delete_rejects_file_outside_upload_root(self) -> None:
        with TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            upload_root = base / "uploads"
            outside = base / "outside.tif"
            outside.write_bytes(b"image")
            with patch.object(settings, "upload_root_dir", str(upload_root)):
                with self.assertRaises(ValueError):
                    LocalFileStorageService.delete_file(str(outside))
            self.assertTrue(outside.exists())

    def test_deletion_locks_upload_before_checking_active_tasks(self) -> None:
        upload = _upload()
        events: list[str] = []

        def lock_upload(db, upload_id, **kwargs):
            events.append("lock")
            return upload

        def has_active(db, upload_id):
            events.append("active_check")
            return True

        with (
            patch(
                "app.repositories.upload_repository."
                "UploadRepository.get_by_id_for_update",
                side_effect=lock_upload,
                create=True,
            ),
            patch(
                "app.repositories.task_repository."
                "TaskRepository.has_active_by_upload",
                side_effect=has_active,
            ),
        ):
            with self.assertRaises(HTTPException) as error:
                UploadService.delete_upload_record(SimpleNamespace(), upload)

        self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(events, ["lock", "active_check"])
        self.assertEqual(upload.status, UploadStatus.COMPLETED)

    def test_storage_failure_keeps_record_and_retry_deletes_all_objects(self) -> None:
        upload = _upload()
        deleted: list[str] = []
        fail_once = True

        def delete_object(uri):
            nonlocal fail_once
            if uri == upload.thumbnail_path and fail_once:
                fail_once = False
                raise OSError("MinIO unavailable")
            deleted.append(uri)

        with (
            patch(
                "app.repositories.upload_repository."
                "UploadRepository.get_by_id_for_update",
                return_value=upload,
                create=True,
            ),
            patch(
                "app.repositories.task_repository."
                "TaskRepository.has_active_by_upload",
                return_value=False,
            ),
            patch(
                "app.services.upload_service.ObjectStorageService.delete",
                side_effect=delete_object,
            ),
            patch(
                "app.services.upload_service.LocalFileStorageService.delete_chunks"
            ) as delete_chunks,
            patch(
                "app.services.upload_service.WalletService.refund_for_upload"
            ) as refund,
            patch(
                "app.services.upload_service.UploadRepository.update",
                side_effect=lambda db, record: record,
            ),
        ):
            with self.assertRaises(OSError):
                UploadService.delete_upload_record(SimpleNamespace(), upload)
            self.assertEqual(upload.status, UploadStatus.COMPLETED)

            UploadService.delete_upload_record(SimpleNamespace(), upload)

        self.assertEqual(upload.status, UploadStatus.DELETED)
        self.assertEqual(
            deleted,
            [upload.final_path, upload.final_path, upload.thumbnail_path],
        )
        delete_chunks.assert_called_once_with(upload.upload_id)
        refund.assert_called_once()

    def test_task_creation_rechecks_upload_status_after_row_lock(self) -> None:
        initially_loaded = _upload()
        locked_upload = _upload(UploadStatus.DELETED)
        user = SimpleNamespace(id=2, is_admin=True)
        request = TaskCreateRequest(
            upload_id="upl_test",
            parameters={"pipeline_name": "as_virtual_transcriptomics"},
        )
        with (
            patch.object(
                TaskService,
                "_get_user_upload_or_404",
                return_value=initially_loaded,
            ),
            patch.object(
                TaskService,
                "_validate_pipeline_parameters",
                return_value={"pipeline_name": "as_virtual_transcriptomics"},
            ),
            patch(
                "app.repositories.upload_repository."
                "UploadRepository.get_by_id_for_update",
                return_value=locked_upload,
                create=True,
            ),
            patch("app.services.task_service.WalletService.attach_task"),
            patch.object(TaskService, "_to_response", return_value=None),
        ):
            with self.assertRaises(HTTPException) as error:
                TaskService.create_task(MagicMock(), user, request)

        self.assertEqual(error.exception.status_code, 400)
