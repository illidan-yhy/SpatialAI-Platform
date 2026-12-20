from pathlib import Path

from fastapi import HTTPException
from fastapi import status
from sqlalchemy.orm import Session

from app.models.upload import UploadStatus
from app.models.upload import Upload
from app.repositories.task_repository import TaskRepository
from app.repositories.upload_repository import UploadRepository
from app.repositories.user_repository import UserRepository
from app.schemas.task import AdminTaskListData
from app.schemas.task import AdminTaskResponse
from app.schemas.upload import AdminUploadListData
from app.schemas.upload import AdminUploadResponse
from app.services.task_service import TaskService
from app.services.upload_service import UploadService


class AdminMonitorService:

    @staticmethod
    def get_upload_or_404(db: Session, upload_id: str) -> Upload:
        upload = UploadRepository.get_by_upload_id(db, upload_id)
        if upload is None or upload.status == UploadStatus.DELETED:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="上传文件不存在",
            )
        return upload

    @staticmethod
    def list_uploads(
            db: Session,
            page: int,
            page_size: int,
            status_filter: str | None = None,
            user_id: int | None = None,
            keyword: str | None = None,
    ) -> AdminUploadListData:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        UploadService._validate_status_filter(status_filter)
        keyword = keyword.strip() if keyword and keyword.strip() else None
        uploads = UploadRepository.list_all(
            db, page, page_size, status_filter, user_id, keyword
        )
        total = UploadRepository.count_all(
            db, status_filter, user_id, keyword
        )
        user_cache = {}
        items = []
        for upload in uploads:
            owner = user_cache.get(upload.user_id)
            if owner is None:
                owner = UserRepository.get_by_id(db, upload.user_id)
                user_cache[upload.user_id] = owner
            data = UploadService.to_response(upload).model_dump()
            items.append(AdminUploadResponse(
                **data,
                user_id=upload.user_id,
                username=owner.username if owner else "未知用户",
            ))
        return AdminUploadListData(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    def delete_upload(db: Session, upload_id: str) -> AdminUploadResponse:
        upload = AdminMonitorService.get_upload_or_404(db, upload_id)
        owner = UserRepository.get_by_id(db, upload.user_id)
        UploadService.delete_upload_record(db, upload)
        return AdminUploadResponse(
            **UploadService.to_response(upload).model_dump(),
            user_id=upload.user_id,
            username=owner.username if owner else "未知用户",
        )

    @staticmethod
    def get_download_location(
            db: Session,
            upload_id: str,
    ) -> tuple[Upload, Path | None, str | None]:
        upload = AdminMonitorService.get_upload_or_404(db, upload_id)
        url = UploadService.get_download_url_for_record(upload)
        path = None if url else UploadService.get_download_path_for_record(upload)
        return upload, path, url

    @staticmethod
    def list_tasks(
            db: Session,
            page: int,
            page_size: int,
            status_filter: str | None = None,
            user_id: int | None = None,
    ) -> AdminTaskListData:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        TaskService._validate_status_filter(status_filter)
        tasks = TaskRepository.list_all(
            db, page, page_size, status_filter, user_id
        )
        total = TaskRepository.count_all(db, status_filter, user_id)
        user_cache = {}
        upload_cache = {}
        items = []
        for task in tasks:
            owner = user_cache.get(task.user_id)
            if owner is None:
                owner = UserRepository.get_by_id(db, task.user_id)
                user_cache[task.user_id] = owner
            task_data = TaskService._to_response(
                task,
                TaskService._get_upload(db, task, upload_cache),
            ).model_dump()
            items.append(AdminTaskResponse(
                **task_data,
                user_id=task.user_id,
                username=owner.username if owner else "未知用户",
            ))
        return AdminTaskListData(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )
