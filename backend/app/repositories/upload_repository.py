from datetime import datetime

from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.upload import Upload
from app.models.upload import UploadStatus


class UploadRepository:

    @staticmethod
    def count_active_by_user(db: Session, user_id: int) -> int:
        statement = select(func.count()).select_from(Upload).where(
            Upload.user_id == user_id,
            Upload.status.in_([
                UploadStatus.CREATED,
                UploadStatus.UPLOADING,
                UploadStatus.PAUSED,
            ]),
        )
        return db.scalar(statement) or 0

    @staticmethod
    def create(
            db: Session,
            upload: Upload,
    ) -> Upload:
        db.add(upload)
        db.commit()
        db.refresh(upload)
        return upload

    @staticmethod
    def get_by_upload_id(
            db: Session,
            upload_id: str,
    ) -> Upload | None:
        statement = select(Upload).where(
            Upload.upload_id == upload_id,
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_upload_id_and_user_id(
            db: Session,
            upload_id: str,
            user_id: int,
    ) -> Upload | None:
        statement = select(Upload).where(
            Upload.upload_id == upload_id,
            Upload.user_id == user_id,
            Upload.status != UploadStatus.DELETED,
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_id(
            db: Session,
            upload_id: int,
    ) -> Upload | None:
        statement = select(Upload).where(
            Upload.id == upload_id,
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_id_for_update(
            db: Session,
            upload_id: int,
            *,
            skip_locked: bool = False,
    ) -> Upload | None:
        statement = (
            select(Upload)
            .where(Upload.id == upload_id)
            .with_for_update(skip_locked=skip_locked)
            .execution_options(populate_existing=True)
        )
        return db.scalar(statement)

    @staticmethod
    def update(
            db: Session,
            upload: Upload,
    ) -> Upload:
        upload.updated_at = datetime.now()
        db.add(upload)
        db.commit()
        db.refresh(upload)
        return upload

    @staticmethod
    def list_by_user(
            db: Session,
            user_id: int,
            page: int,
            page_size: int,
            status: str | None = None,
    ) -> list[Upload]:
        statement = select(Upload).where(
            Upload.user_id == user_id,
            Upload.status != UploadStatus.DELETED,
        )

        if status:
            statement = statement.where(
                Upload.status == status,
            )

        statement = statement.order_by(
            Upload.created_at.desc(),
        ).offset(
            (page - 1) * page_size,
        ).limit(
            page_size,
        )

        return list(db.scalars(statement).all())

    @staticmethod
    def count_by_user(
            db: Session,
            user_id: int,
            status: str | None = None,
    ) -> int:
        statement = select(func.count()).select_from(Upload).where(
            Upload.user_id == user_id,
            Upload.status != UploadStatus.DELETED,
        )

        if status:
            statement = statement.where(
                Upload.status == status,
            )

        return db.scalar(statement) or 0

    @staticmethod
    def list_all(
            db: Session,
            page: int,
            page_size: int,
            status_filter: str | None = None,
            user_id: int | None = None,
            keyword: str | None = None,
    ) -> list[Upload]:
        statement = select(Upload).where(
            Upload.status != UploadStatus.DELETED,
        )
        if status_filter:
            statement = statement.where(Upload.status == status_filter)
        if user_id is not None:
            statement = statement.where(Upload.user_id == user_id)
        if keyword:
            pattern = f"%{keyword}%"
            statement = statement.where(or_(
                Upload.original_filename.ilike(pattern),
                Upload.upload_id.ilike(pattern),
            ))
        statement = statement.order_by(Upload.created_at.desc()).offset(
            (page - 1) * page_size
        ).limit(page_size)
        return list(db.scalars(statement).all())

    @staticmethod
    def count_all(
            db: Session,
            status_filter: str | None = None,
            user_id: int | None = None,
            keyword: str | None = None,
    ) -> int:
        statement = select(func.count()).select_from(Upload).where(
            Upload.status != UploadStatus.DELETED,
        )
        if status_filter:
            statement = statement.where(Upload.status == status_filter)
        if user_id is not None:
            statement = statement.where(Upload.user_id == user_id)
        if keyword:
            pattern = f"%{keyword}%"
            statement = statement.where(or_(
                Upload.original_filename.ilike(pattern),
                Upload.upload_id.ilike(pattern),
            ))
        return db.scalar(statement) or 0

    @staticmethod
    def mark_failed(
            db: Session,
            upload: Upload,
            error_message: str,
    ) -> Upload:
        upload.status = UploadStatus.FAILED
        upload.error_message = error_message
        return UploadRepository.update(db, upload)
