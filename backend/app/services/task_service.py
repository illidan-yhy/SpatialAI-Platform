from uuid import uuid4

from fastapi import HTTPException
from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.task import Task
from app.models.task import TaskStatus
from app.models.upload import Upload
from app.models.upload import UploadStatus
from app.models.user import User
from app.repositories.concurrency_repository import ConcurrencyRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.upload_repository import UploadRepository
from app.schemas.task import TaskCreateRequest
from app.schemas.task import TaskListData
from app.schemas.task import TaskResponse
from app.services.pipeline_registry import PipelineRegistry
from app.services.medical_metadata_service import MedicalMetadataService
from app.services.wallet_service import WalletService


class TaskService:

    allowed_task_types = {
        "spatial_omics_pipeline",
    }

    terminal_statuses = {
        TaskStatus.SUCCEEDED,
        TaskStatus.FAILED,
        TaskStatus.CANCELLED,
    }

    @staticmethod
    def create_task(
            db: Session,
            user: User,
            request: TaskCreateRequest,
    ) -> TaskResponse:
        upload = TaskService._get_user_upload_or_404(
            db,
            user,
            request.upload_id,
        )
        upload = UploadRepository.get_by_id_for_update(db, upload.id)
        if upload is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="上传任务不存在",
            )
        TaskService._ensure_upload_completed(upload)
        TaskService._validate_task_type(request.task_type)
        parameters = TaskService._validate_pipeline_parameters(
            request.task_type,
            request.parameters,
        )

        if not user.is_admin:
            ConcurrencyRepository.lock_user_activity(db, user.id)
            if (
                    TaskRepository.count_active_by_user(db, user.id)
                    >= settings.user_max_active_tasks
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="当前已有排队中或分析中的任务，请等待完成后再提交",
                )

        task = Task(
            task_id=f"task_{uuid4().hex}",
            user_id=user.id,
            upload_id=upload.id,
            task_type=request.task_type,
            model_name=request.model_name,
            status=TaskStatus.QUEUED,
            progress=0,
            stage="queued",
            stage_message="任务已创建，等待计算节点领取",
            parameters=parameters,
        )
        try:
            db.add(task)
            db.flush()
            WalletService.attach_task(db, user, upload, task)
            db.commit()
            db.refresh(task)
        except Exception:
            db.rollback()
            raise
        return TaskService._to_response(task, upload)

    @staticmethod
    def list_tasks(
            db: Session,
            user: User,
            page: int,
            page_size: int,
            status_filter: str | None = None,
            upload_id: str | None = None,
    ) -> TaskListData:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        TaskService._validate_status_filter(status_filter)

        upload_db_id = None
        if upload_id:
            upload = TaskService._get_user_upload_or_404(db, user, upload_id)
            upload_db_id = upload.id

        tasks = TaskRepository.list_by_user(
            db,
            user.id,
            page,
            page_size,
            status_filter,
            upload_db_id,
        )
        total = TaskRepository.count_by_user(
            db,
            user.id,
            status_filter,
            upload_db_id,
        )

        upload_cache: dict[int, Upload] = {}
        return TaskListData(
            items=[
                TaskService._to_response(
                    task,
                    TaskService._get_upload(
                        db,
                        task,
                        upload_cache,
                    ),
                )
                for task in tasks
            ],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    def get_task(
            db: Session,
            user: User,
            task_id: str,
    ) -> TaskResponse:
        task = TaskService._get_user_task_or_404(db, user, task_id)
        return TaskService._to_response(
            task,
            TaskService._get_upload(db, task, {}),
        )

    @staticmethod
    def cancel_task(
            db: Session,
            user: User,
            task_id: str,
    ) -> TaskResponse:
        task = TaskService._get_user_task_or_404(db, user, task_id)

        if task.status != TaskStatus.QUEUED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="当前任务状态不允许取消",
            )

        WalletService.refund_for_task(db, task, "用户取消排队中的分析任务")
        TaskRepository.mark_cancelled(db, task)
        return TaskService._to_response(
            task,
            TaskService._get_upload(db, task, {}),
        )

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
    def _ensure_upload_completed(upload: Upload) -> None:
        if upload.status != UploadStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="上传文件尚未完成，不能创建任务",
            )

    @staticmethod
    def _validate_task_type(task_type: str) -> None:
        if task_type not in TaskService.allowed_task_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的任务类型",
            )

    @staticmethod
    def _validate_pipeline_parameters(
            task_type: str,
            parameters: dict,
    ) -> dict:
        parameters = dict(parameters or {})
        pipeline_name = str(
            parameters.get("pipeline_name")
            or settings.pipeline_default_name
        ).strip()
        if not pipeline_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="缺少 pipeline_name",
            )
        if not PipelineRegistry.supports(task_type, pipeline_name):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的空间组学 pipeline",
            )

        forbidden = {
            "model_path",
            "runtime_root",
            "output_parent_name",
            "gpu_ids",
            "cellpose_gpu_ids",
            "pipeline_python_path",
            "pipeline_script_path",
        }
        invalid = sorted(forbidden.intersection(parameters))
        if invalid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不允许由用户设置参数: {invalid}",
            )

        TaskService._resolve_disease(parameters)
        TaskService._resolve_panel(parameters)

        parameters["pipeline_name"] = pipeline_name
        return parameters

    @staticmethod
    def _resolve_disease(parameters: dict) -> None:
        disease_code = parameters.get("disease_code")
        manual_name = parameters.get("disease_name")
        if disease_code and manual_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="disease_code 和 disease_name 只能提交一个",
            )
        if disease_code:
            if not isinstance(disease_code, str):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="disease_code 格式不正确",
                )
            disease = MedicalMetadataService.get_disease(disease_code)
            if disease is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="不支持的肿瘤类型编码",
                )
            parameters["disease_code"] = disease.code
            parameters["disease_name"] = disease.canonical_name
            parameters["disease_name_zh"] = disease.name_zh
            parameters["disease_source"] = "catalog"
            return

        if not isinstance(manual_name, str) or not manual_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="请选择肿瘤类型或手动输入肿瘤名称",
            )
        manual_name = manual_name.strip()
        if len(manual_name) > 200 or any(
                ord(character) < 32 for character in manual_name
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="手动输入的肿瘤名称格式不正确",
            )
        parameters["disease_name"] = manual_name
        parameters["disease_source"] = "manual"

    @staticmethod
    def _resolve_panel(parameters: dict) -> None:
        panel_code = parameters.get("panel_code")
        legacy_panel_name = parameters.get("panel_name")
        if panel_code and legacy_panel_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="panel_code 和 panel_name 只能提交一个",
            )

        panel = None
        if panel_code:
            if isinstance(panel_code, str):
                panel = MedicalMetadataService.get_panel(panel_code)
        elif legacy_panel_name:
            if isinstance(legacy_panel_name, str):
                panel = MedicalMetadataService.get_panel_by_name(
                    legacy_panel_name
                )
        else:
            panel = MedicalMetadataService.get_panel(
                settings.spatialomics_default_panel_code
            )

        if panel is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的Panel配置",
            )
        parameters["panel_code"] = panel.code
        parameters["panel_name"] = panel.canonical_name

    @staticmethod
    def _validate_status_filter(status_filter: str | None) -> None:
        if status_filter is None:
            return
        allowed_statuses = {
            TaskStatus.QUEUED,
            TaskStatus.RUNNING,
            TaskStatus.SUCCEEDED,
            TaskStatus.FAILED,
            TaskStatus.CANCELLED,
        }
        if status_filter not in allowed_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="任务状态过滤条件不合法",
            )

    @staticmethod
    def _get_upload(
            db: Session,
            task: Task,
            cache: dict[int, Upload],
    ) -> Upload | None:
        if task.upload_id in cache:
            return cache[task.upload_id]

        upload = UploadRepository.get_by_id(db, task.upload_id)
        if upload is not None:
            cache[task.upload_id] = upload
        return upload

    @staticmethod
    def _to_response(
            task: Task,
            upload: Upload | None,
    ) -> TaskResponse:
        return TaskResponse(
            task_id=task.task_id,
            upload_id=(
                upload.upload_id if upload else str(task.upload_id)
            ),
            original_filename=(
                upload.original_filename if upload else None
            ),
            task_type=task.task_type,
            model_name=task.model_name,
            status=task.status,
            progress=task.progress,
            stage=task.stage,
            stage_message=task.stage_message,
            parameters=task.parameters or {},
            error_message=task.error_message,
            worker_id=task.worker_id,
            attempt_count=task.attempt_count or 0,
            created_at=task.created_at,
            updated_at=task.updated_at,
            started_at=task.started_at,
            finished_at=task.finished_at,
            cancelled_at=task.cancelled_at,
        )
