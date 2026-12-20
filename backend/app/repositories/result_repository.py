from datetime import datetime

from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.result import Result
from app.models.task import Task
from app.models.task import TaskStatus
from app.models.result import ResultStatus


class ResultRepository:

    @staticmethod
    def get_latest_by_task_db_id(
            db: Session,
            task_db_id: int,
    ) -> Result | None:
        statement = select(Result).where(
            Result.task_id == task_db_id,
            Result.status != ResultStatus.DELETED,
        ).order_by(Result.created_at.desc()).limit(1)
        return db.scalar(statement)

    @staticmethod
    def create(
            db: Session,
            result: Result,
    ) -> Result:
        db.add(result)
        db.commit()
        db.refresh(result)
        return result

    @staticmethod
    def update(
            db: Session,
            result: Result,
    ) -> Result:
        result.updated_at = datetime.now()
        db.add(result)
        db.commit()
        db.refresh(result)
        return result

    @staticmethod
    def get_by_result_id(
            db: Session,
            result_id: str,
    ) -> Result | None:
        statement = select(Result).where(
            Result.result_id == result_id,
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_result_id_and_user_id(
            db: Session,
            result_id: str,
            user_id: int,
    ) -> Result | None:
        statement = select(Result).where(
            Result.result_id == result_id,
            Result.user_id == user_id,
            Result.status != ResultStatus.DELETED,
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_task_db_id_and_user_id(
            db: Session,
            task_db_id: int,
            user_id: int,
    ) -> Result | None:
        statement = select(Result).where(
            Result.task_id == task_db_id,
            Result.user_id == user_id,
            Result.status != ResultStatus.DELETED,
        ).order_by(
            Result.created_at.desc(),
        )
        return db.scalar(statement)

    @staticmethod
    def list_by_user(
            db: Session,
            user_id: int,
            page: int,
            page_size: int,
            status: str | None = None,
            task_db_id: int | None = None,
    ) -> list[Result]:
        statement = select(Result).where(
            Result.user_id == user_id,
            Result.status != ResultStatus.DELETED,
        )

        if status:
            statement = statement.where(
                Result.status == status,
            )

        if task_db_id is not None:
            statement = statement.where(
                Result.task_id == task_db_id,
            )

        statement = statement.order_by(
            Result.created_at.desc(),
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
            task_db_id: int | None = None,
    ) -> int:
        statement = select(func.count()).select_from(Result).where(
            Result.user_id == user_id,
            Result.status != ResultStatus.DELETED,
        )

        if status:
            statement = statement.where(
                Result.status == status,
            )

        if task_db_id is not None:
            statement = statement.where(
                Result.task_id == task_db_id,
            )

        return db.scalar(statement) or 0

    @staticmethod
    def create_result_and_mark_task_succeeded(
            db: Session,
            result: Result,
            task: Task,
    ) -> Result:
        now = datetime.now()
        task.status = TaskStatus.SUCCEEDED
        task.progress = 100
        task.stage = "completed"
        task.stage_message = "分析完成，结果可下载"
        task.error_message = None
        task.finished_at = now
        task.heartbeat_at = None
        task.updated_at = now
        result.created_at = result.created_at or now
        result.updated_at = now
        db.add(result)
        db.add(task)
        db.commit()
        db.refresh(result)
        db.refresh(task)
        return result

    @staticmethod
    def mark_deleted(
            db: Session,
            result: Result,
    ) -> Result:
        result.status = ResultStatus.DELETED
        result.deleted_at = datetime.now()
        return ResultRepository.update(db, result)
