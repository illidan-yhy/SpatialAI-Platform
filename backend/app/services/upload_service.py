import math
from datetime import datetime
from pathlib import Path
from pathlib import PurePath
from uuid import uuid4

from fastapi import HTTPException
from fastapi import UploadFile as FastAPIUploadFile
from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.upload import Upload
from app.models.upload import UploadStatus
from app.models.user import User
from app.repositories.concurrency_repository import ConcurrencyRepository
from app.repositories.upload_repository import UploadRepository
from app.schemas.upload import UploadChunkResponse
from app.schemas.upload import UploadCompleteResponse
from app.schemas.upload import UploadCreateRequest
from app.schemas.upload import UploadListData
from app.schemas.upload import UploadResponse
from app.schemas.upload import UploadRenameRequest
from app.services.local_file_storage_service import LocalFileStorageService
from app.services.object_storage_service import ObjectStorageService
from app.services.wallet_service import WalletService


class UploadService:

    terminal_statuses = {
        UploadStatus.COMPLETED,
        UploadStatus.FAILED,
        UploadStatus.DELETED,
    }

    @staticmethod
    def create_upload(
            db: Session,
            user: User,
            request: UploadCreateRequest,
    ) -> UploadResponse:
        if not user.is_admin:
            ConcurrencyRepository.lock_user_activity(db, user.id)
            if (
                    UploadRepository.count_active_by_user(db, user.id)
                    >= settings.user_max_active_uploads
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="当前已有正在上传或暂停的文件，请完成或取消后再上传",
                )
        original_filename = UploadService._safe_filename(
            request.original_filename
        )
        file_ext = UploadService._get_allowed_extension(original_filename)
        content_type = request.content_type.strip().lower()
        UploadService._validate_content_type(content_type)
        UploadService._validate_total_size(request.total_size)
        chunk_size = UploadService._normalize_chunk_size(
            request.chunk_size,
            request.total_size,
        )
        total_chunks = math.ceil(request.total_size / chunk_size)
        upload_id = f"upl_{uuid4().hex}"
        stored_filename = f"{upload_id}_{uuid4().hex}{file_ext}"
        temp_dir = str(
            LocalFileStorageService.get_chunk_dir(upload_id)
        )

        upload = Upload(
            upload_id=upload_id,
            user_id=user.id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            content_type=content_type,
            file_ext=file_ext,
            total_size=request.total_size,
            chunk_size=chunk_size,
            total_chunks=total_chunks,
            uploaded_chunks=[],
            uploaded_bytes=0,
            sha256=request.sha256,
            status=UploadStatus.CREATED,
            temp_dir=temp_dir,
        )
        try:
            db.add(upload)
            db.flush()
            WalletService.reserve_for_upload(db, user, upload)
            db.commit()
            db.refresh(upload)
        except Exception:
            db.rollback()
            raise
        return UploadService.to_response(upload)

    @staticmethod
    def upload_chunk(
            db: Session,
            user: User,
            upload_id: str,
            chunk_index: int,
            file: FastAPIUploadFile,
    ) -> UploadChunkResponse:
        upload = UploadService._get_user_upload_or_404(db, user, upload_id)
        upload = UploadRepository.get_by_id_for_update(db, upload.id)
        if upload is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="上传任务不存在",
            )
        UploadService._ensure_upload_can_accept_chunk(upload)
        UploadService._validate_chunk_index(upload, chunk_index)
        expected_size = UploadService._expected_chunk_size(upload, chunk_index)

        LocalFileStorageService.save_chunk(
            file,
            upload.upload_id,
            chunk_index,
            expected_size,
        )

        # A pause request may arrive while the current chunk is being written.
        # Keep the completed chunk, but do not overwrite the persisted pause.
        db.refresh(upload)

        uploaded_chunks = set(upload.uploaded_chunks or [])
        uploaded_chunks.add(chunk_index)
        upload.uploaded_chunks = sorted(uploaded_chunks)
        upload.uploaded_bytes = sum(
            UploadService._expected_chunk_size(upload, index)
            for index in upload.uploaded_chunks
        )
        if upload.status != UploadStatus.PAUSED:
            upload.status = UploadStatus.UPLOADING
        upload.error_message = None
        UploadRepository.update(db, upload)

        return UploadChunkResponse(
            upload_id=upload.upload_id,
            chunk_index=chunk_index,
            uploaded_chunks=upload.uploaded_chunks,
            uploaded_chunks_count=len(upload.uploaded_chunks),
            uploaded_bytes=upload.uploaded_bytes,
            status=upload.status,
        )

    @staticmethod
    def complete_upload(
            db: Session,
            user: User,
            upload_id: str,
    ) -> UploadCompleteResponse:
        upload = UploadService._get_user_upload_or_404(db, user, upload_id)
        upload = UploadRepository.get_by_id_for_update(db, upload.id)
        if upload is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="上传任务不存在",
            )

        if upload.status == UploadStatus.COMPLETED:
            return UploadService._to_complete_response(upload)

        if upload.status in {
            UploadStatus.PAUSED,
            UploadStatus.FAILED,
            UploadStatus.DELETED,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="当前上传状态不允许完成",
            )

        missing_chunks = UploadService._missing_chunks(upload)
        if missing_chunks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"缺少分片: {missing_chunks}",
            )

        try:
            final_path, computed_sha256 = LocalFileStorageService.merge_chunks(
                upload
            )

            if upload.sha256 and upload.sha256 != computed_sha256:
                upload.status = UploadStatus.FAILED
                upload.error_message = "文件 SHA256 校验失败"
                upload.computed_sha256 = computed_sha256
                WalletService.refund_for_upload(
                    db, upload, "文件 SHA256 校验失败"
                )
                UploadRepository.update(db, upload)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="文件 SHA256 校验失败",
                )

            persistent_path = str(final_path)
            if ObjectStorageService.uses_minio():
                object_name = (
                    f"users/{user.id}/uploads/{upload.upload_id}/"
                    f"{upload.stored_filename}"
                )
                persistent_path = ObjectStorageService.upload_file(
                    final_path,
                    settings.s3_bucket_name,
                    object_name,
                    upload.content_type,
                )

            upload.status = UploadStatus.COMPLETED
            upload.uploaded_chunks = list(range(upload.total_chunks))
            upload.uploaded_bytes = upload.total_size
            upload.computed_sha256 = computed_sha256
            upload.final_path = persistent_path
            upload.completed_at = datetime.now()
            upload.error_message = None
            WalletService.extend_reservation_after_upload(db, upload)
            UploadRepository.update(db, upload)
            LocalFileStorageService.delete_chunks(upload.upload_id)
            if ObjectStorageService.uses_minio():
                LocalFileStorageService.delete_file(str(final_path))
            return UploadService._to_complete_response(upload)
        except HTTPException:
            raise
        except Exception as exc:
            WalletService.refund_for_upload(db, upload, "上传处理失败")
            UploadRepository.mark_failed(db, upload, str(exc))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="完成上传失败",
            ) from exc

    @staticmethod
    def get_status(
            db: Session,
            user: User,
            upload_id: str,
    ) -> UploadResponse:
        upload = UploadService._get_user_upload_or_404(db, user, upload_id)
        return UploadService.to_response(upload)

    @staticmethod
    def list_uploads(
            db: Session,
            user: User,
            page: int,
            page_size: int,
            status_filter: str | None = None,
    ) -> UploadListData:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        UploadService._validate_status_filter(status_filter)

        uploads = UploadRepository.list_by_user(
            db,
            user.id,
            page,
            page_size,
            status_filter,
        )
        total = UploadRepository.count_by_user(
            db,
            user.id,
            status_filter,
        )

        return UploadListData(
            items=[UploadService.to_response(upload) for upload in uploads],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    def delete_upload(
            db: Session,
            user: User,
            upload_id: str,
    ) -> UploadResponse:
        upload = UploadService._get_user_upload_or_404(db, user, upload_id)
        UploadService.delete_upload_record(db, upload)
        return UploadService.to_response(upload)

    @staticmethod
    def pause_upload(
            db: Session,
            user: User,
            upload_id: str,
    ) -> UploadResponse:
        upload = UploadService._get_user_upload_or_404(db, user, upload_id)
        if upload.status == UploadStatus.PAUSED:
            return UploadService.to_response(upload)
        if upload.status not in {
            UploadStatus.CREATED,
            UploadStatus.UPLOADING,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="当前上传状态不允许暂停",
            )
        upload.status = UploadStatus.PAUSED
        UploadRepository.update(db, upload)
        return UploadService.to_response(upload)

    @staticmethod
    def resume_upload(
            db: Session,
            user: User,
            upload_id: str,
    ) -> UploadResponse:
        upload = UploadService._get_user_upload_or_404(db, user, upload_id)
        if upload.status != UploadStatus.PAUSED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="只有已暂停的上传可以恢复",
            )
        upload.status = (
            UploadStatus.UPLOADING
            if upload.uploaded_chunks else UploadStatus.CREATED
        )
        UploadRepository.update(db, upload)
        return UploadService.to_response(upload)

    @staticmethod
    def rename_upload(
            db: Session,
            user: User,
            upload_id: str,
            request: UploadRenameRequest,
    ) -> UploadResponse:
        upload = UploadService._get_user_upload_or_404(db, user, upload_id)
        name = UploadService._safe_filename(request.name)
        suffix = PurePath(name).suffix.lower()
        if suffix and suffix != upload.file_ext:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="重命名不能修改文件扩展名",
            )
        if not suffix and upload.file_ext:
            name = f"{name}{upload.file_ext}"
        upload.original_filename = name
        UploadRepository.update(db, upload)
        return UploadService.to_response(upload)

    @staticmethod
    def delete_upload_record(db: Session, upload: Upload) -> Upload:
        from app.repositories.task_repository import TaskRepository

        upload = UploadRepository.get_by_id_for_update(db, upload.id)
        if upload is None or upload.status == UploadStatus.DELETED:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="上传任务不存在",
            )
        if TaskRepository.has_active_by_upload(db, upload.id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="图片存在排队中或执行中的任务，暂时不能删除",
            )
        if ObjectStorageService.is_minio_uri(upload.final_path):
            ObjectStorageService.delete(upload.final_path)
        elif upload.final_path:
            LocalFileStorageService.delete_file(upload.final_path)
        elif ObjectStorageService.uses_minio():
            ObjectStorageService.delete(
                f"minio://{settings.s3_bucket_name}/users/{upload.user_id}"
                f"/uploads/{upload.upload_id}/{upload.stored_filename}"
            )
        if ObjectStorageService.is_minio_uri(upload.thumbnail_path):
            ObjectStorageService.delete(upload.thumbnail_path)
        else:
            LocalFileStorageService.delete_file(upload.thumbnail_path)
        staging_path = LocalFileStorageService.get_final_path(
            upload.user_id, upload.upload_id, upload.stored_filename
        )
        LocalFileStorageService.delete_file(str(staging_path))
        LocalFileStorageService.delete_chunks(upload.upload_id)
        WalletService.refund_for_upload(db, upload, "上传被取消或删除")
        upload.status = UploadStatus.DELETED
        upload.deleted_at = datetime.now()
        upload.error_message = None
        UploadRepository.update(db, upload)
        return upload

    @staticmethod
    def get_download_path_for_record(upload: Upload) -> Path:
        if upload.status != UploadStatus.COMPLETED or not upload.final_path:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件尚未上传完成",
            )
        path = Path(upload.final_path).resolve()
        if not path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在",
            )
        return path

    @staticmethod
    def get_download_url_for_record(upload: Upload) -> str | None:
        if upload.status != UploadStatus.COMPLETED or not upload.final_path:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件尚未上传完成",
            )
        if not ObjectStorageService.is_minio_uri(upload.final_path):
            return None
        return ObjectStorageService.presigned_download_url(upload.final_path)

    @staticmethod
    def to_response(upload: Upload) -> UploadResponse:
        return UploadResponse(
            upload_id=upload.upload_id,
            original_filename=upload.original_filename,
            content_type=upload.content_type,
            total_size=upload.total_size,
            chunk_size=upload.chunk_size,
            total_chunks=upload.total_chunks,
            uploaded_chunks=upload.uploaded_chunks or [],
            uploaded_chunks_count=len(upload.uploaded_chunks or []),
            uploaded_bytes=upload.uploaded_bytes,
            sha256=upload.sha256,
            computed_sha256=upload.computed_sha256,
            status=upload.status,
            error_message=upload.error_message,
            created_at=upload.created_at,
            updated_at=upload.updated_at,
            completed_at=upload.completed_at,
            deleted_at=upload.deleted_at,
        )

    @staticmethod
    def _to_complete_response(upload: Upload) -> UploadCompleteResponse:
        return UploadCompleteResponse(
            upload_id=upload.upload_id,
            status=upload.status,
            total_size=upload.total_size,
            uploaded_bytes=upload.uploaded_bytes,
            sha256=upload.sha256,
            computed_sha256=upload.computed_sha256 or "",
            completed_at=upload.completed_at,
        )

    @staticmethod
    def _get_user_upload_or_404(
            db: Session,
            user: User,
            upload_id: str,
    ) -> Upload:
        upload = UploadRepository.get_by_upload_id_and_user_id(
            db,
            upload_id,
            user.id,
        )
        if upload is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="上传任务不存在",
            )
        return upload

    @staticmethod
    def _ensure_upload_can_accept_chunk(upload: Upload) -> None:
        if upload.status == UploadStatus.PAUSED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="上传已暂停，请恢复后继续上传分片",
            )
        if upload.status in UploadService.terminal_statuses:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="当前上传状态不允许继续上传分片",
            )

    @staticmethod
    def _validate_chunk_index(upload: Upload, chunk_index: int) -> None:
        if chunk_index < 0 or chunk_index >= upload.total_chunks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="分片索引不合法",
            )

    @staticmethod
    def _expected_chunk_size(upload: Upload, chunk_index: int) -> int:
        if chunk_index < upload.total_chunks - 1:
            return upload.chunk_size
        return upload.total_size - upload.chunk_size * (upload.total_chunks - 1)

    @staticmethod
    def _missing_chunks(upload: Upload) -> list[int]:
        uploaded_chunks = set(upload.uploaded_chunks or [])
        missing = []
        for index in range(upload.total_chunks):
            if index not in uploaded_chunks:
                missing.append(index)
                continue
            if not LocalFileStorageService.chunk_exists(upload.upload_id, index):
                missing.append(index)
        return missing

    @staticmethod
    def _safe_filename(filename: str) -> str:
        name = PurePath(filename).name.strip()
        if not name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件名不能为空",
            )
        return name

    @staticmethod
    def _get_allowed_extension(filename: str) -> str:
        suffix = PurePath(filename).suffix.lower()
        if suffix not in settings.upload_allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的文件扩展名",
            )
        return suffix

    @staticmethod
    def _validate_content_type(content_type: str) -> None:
        if content_type not in settings.upload_allowed_content_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的文件类型",
            )

    @staticmethod
    def _validate_total_size(total_size: int) -> None:
        if total_size <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件大小必须大于0",
            )
        if total_size > settings.upload_max_file_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="文件大小超过限制",
            )

    @staticmethod
    def _normalize_chunk_size(
            chunk_size: int | None,
            total_size: int,
    ) -> int:
        chunk_size = chunk_size or settings.upload_default_chunk_size
        if chunk_size < settings.upload_min_chunk_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="分片大小不能小于最小限制",
            )
        if chunk_size > settings.upload_max_chunk_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="分片大小不能超过最大限制",
            )
        return min(chunk_size, total_size)

    @staticmethod
    def _validate_status_filter(status_filter: str | None) -> None:
        if status_filter is None:
            return
        allowed_statuses = {
            UploadStatus.CREATED,
            UploadStatus.UPLOADING,
            UploadStatus.PAUSED,
            UploadStatus.COMPLETED,
            UploadStatus.FAILED,
            UploadStatus.DELETED,
        }
        if status_filter not in allowed_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="上传状态过滤条件不合法",
            )
