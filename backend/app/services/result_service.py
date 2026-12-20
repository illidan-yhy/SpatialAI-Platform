from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.result import Result
from app.models.result import ResultStatus
from app.models.task import Task
from app.models.user import User
from app.repositories.result_repository import ResultRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.upload_repository import UploadRepository
from app.schemas.result import ResultCreateRequest
from app.schemas.result import ResultListData
from app.schemas.result import ResultResponse
from app.services.object_storage_service import ObjectStorageService
from app.services.pipeline_executor import PipelineExecutionResult
from app.services.wallet_service import WalletService


class ResultService:

    @staticmethod
    def result_root() -> Path:
        root = Path(settings.result_root_dir).resolve()
        root.mkdir(parents=True, exist_ok=True)
        return root

    @staticmethod
    def create_result_for_task(
            db: Session,
            task: Task,
            request: ResultCreateRequest,
    ) -> ResultResponse:
        result = Result(
            result_id=f"res_{uuid4().hex}",
            task_id=task.id,
            user_id=task.user_id,
            upload_id=task.upload_id,
            result_name=request.result_name,
            result_type=request.result_type,
            status=ResultStatus.GENERATED,
            result_json=request.result_json,
            artifact_path=request.artifact_path,
            file_size=request.file_size,
            mime_type=request.mime_type,
            error_message=request.error_message,
        )
        ResultRepository.create(db, result)
        return ResultService._to_response(db, result)

    @staticmethod
    def create_success_result(
            db: Session,
            task: Task,
            result_json: dict,
            result_name: str = "Inference result",
            result_type: str = "inference",
    ) -> ResultResponse:
        result = Result(
            result_id=f"res_{uuid4().hex}",
            task_id=task.id,
            user_id=task.user_id,
            upload_id=task.upload_id,
            result_name=result_name,
            result_type=result_type,
            status=ResultStatus.GENERATED,
            result_json=result_json,
        )
        WalletService.consume_for_task(db, task)
        ResultRepository.create_result_and_mark_task_succeeded(
            db,
            result,
            task,
        )
        return ResultService._to_response(db, result)

    @staticmethod
    def create_pipeline_result(
            db: Session,
            task: Task,
            execution: PipelineExecutionResult,
    ) -> ResultResponse:
        result = Result(
            result_id=f"res_{uuid4().hex}",
            task_id=task.id,
            user_id=task.user_id,
            upload_id=task.upload_id,
            result_name=execution.result_name,
            result_type=execution.result_type,
            status=ResultStatus.GENERATED,
            result_json=execution.result_json,
            artifact_path=execution.artifact_path,
            file_size=execution.file_size,
            mime_type=execution.mime_type,
        )
        WalletService.consume_for_task(db, task)
        ResultRepository.create_result_and_mark_task_succeeded(db, result, task)
        return ResultService._to_response(db, result)

    @staticmethod
    def list_results(
            db: Session,
            user: User,
            page: int,
            page_size: int,
            status_filter: str | None = None,
            task_id: str | None = None,
    ) -> ResultListData:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        ResultService._validate_status_filter(status_filter)

        task_db_id = None
        if task_id:
            task = ResultService._get_user_task_or_404(db, user, task_id)
            task_db_id = task.id

        results = ResultRepository.list_by_user(
            db,
            user.id,
            page,
            page_size,
            status_filter,
            task_db_id,
        )
        total = ResultRepository.count_by_user(
            db,
            user.id,
            status_filter,
            task_db_id,
        )

        return ResultListData(
            items=[
                ResultService._to_response(db, result)
                for result in results
            ],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    def get_result(
            db: Session,
            user: User,
            result_id: str,
    ) -> ResultResponse:
        result = ResultService._get_user_result_or_404(
            db,
            user,
            result_id,
        )
        return ResultService._to_response(db, result)

    @staticmethod
    def get_task_result(
            db: Session,
            user: User,
            task_id: str,
    ) -> ResultResponse:
        task = ResultService._get_user_task_or_404(db, user, task_id)
        result = ResultRepository.get_by_task_db_id_and_user_id(
            db,
            task.id,
            user.id,
        )
        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务结果不存在",
            )
        return ResultService._to_response(db, result)

    @staticmethod
    def get_artifact_path(
            db: Session,
            user: User,
            result_id: str,
    ) -> Path:
        result = ResultService._get_user_result_or_404(
            db,
            user,
            result_id,
        )
        if not result.artifact_path:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="结果没有可下载的产物文件",
            )

        path = Path(result.artifact_path).resolve()
        allowed_roots = {
            ResultService.result_root(),
            Path(settings.pipeline_runtime_root).resolve(),
        }
        if not any(root in [path, *path.parents] for root in allowed_roots):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="结果文件路径不合法",
            )
        if not path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="结果文件不存在",
            )
        return path

    @staticmethod
    def get_artifact_url(
            db: Session,
            user: User,
            result_id: str,
    ) -> str | None:
        result = ResultService._get_user_result_or_404(db, user, result_id)
        if not result.artifact_path:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="结果没有可下载的产物文件",
            )
        if not ObjectStorageService.is_minio_uri(result.artifact_path):
            return None
        return ObjectStorageService.presigned_download_url(
            result.artifact_path
        )

    @staticmethod
    def delete_result(
            db: Session,
            user: User,
            result_id: str,
    ) -> ResultResponse:
        result = ResultService._get_user_result_or_404(
            db,
            user,
            result_id,
        )
        artifact_uris = {result.artifact_path} if result.artifact_path else set()
        result_artifacts = (result.result_json or {}).get("artifacts", {})
        if isinstance(result_artifacts, dict):
            artifact_uris.update(
                value
                for value in result_artifacts.values()
                if isinstance(value, str)
            )
        for artifact_uri in artifact_uris:
            if ObjectStorageService.is_minio_uri(artifact_uri):
                ObjectStorageService.delete(artifact_uri)
        ResultRepository.mark_deleted(db, result)
        return ResultService._to_response(db, result)

    @staticmethod
    def _get_user_result_or_404(
            db: Session,
            user: User,
            result_id: str,
    ) -> Result:
        result = ResultRepository.get_by_result_id_and_user_id(
            db,
            result_id,
            user.id,
        )
        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="结果不存在",
            )
        return result

    @staticmethod
    def _get_user_task_or_404(
            db: Session,
            user: User,
            task_id: str,
    ) -> Task:
        task = TaskRepository.get_by_task_id_and_user_id(
            db,
            task_id,
            user.id,
        )
        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在",
            )
        return task

    @staticmethod
    def _validate_status_filter(status_filter: str | None) -> None:
        if status_filter is None:
            return
        allowed_statuses = {
            ResultStatus.GENERATED,
            ResultStatus.DELETED,
        }
        if status_filter not in allowed_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="结果状态过滤条件不合法",
            )

    @staticmethod
    def _to_response(
            db: Session,
            result: Result,
    ) -> ResultResponse:
        task = TaskRepository.get_by_id(db, result.task_id)
        upload = UploadRepository.get_by_id(db, result.upload_id)
        return ResultResponse(
            result_id=result.result_id,
            task_id=task.task_id if task else str(result.task_id),
            upload_id=upload.upload_id if upload else str(result.upload_id),
            result_name=result.result_name,
            result_type=result.result_type,
            status=result.status,
            result_json=result.result_json,
            has_artifact=bool(result.artifact_path),
            file_size=result.file_size,
            mime_type=result.mime_type,
            error_message=result.error_message,
            created_at=result.created_at,
            updated_at=result.updated_at,
            deleted_at=result.deleted_at,
        )
