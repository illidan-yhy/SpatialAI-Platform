from fastapi import HTTPException
from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.upload import UploadStatus
from app.models.user import User
from app.repositories.result_repository import ResultRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.upload_repository import UploadRepository
from app.schemas.workflow import WorkflowProgressResponse


class WorkflowProgressService:
    stage_labels = {
        "uploading": "上传文件",
        "upload_paused": "上传已暂停",
        "upload_failed": "上传失败",
        "ready_to_submit": "等待提交分析",
        "queued": "排队等待",
        "preparing_input": "准备输入文件",
        "image_preprocessing": "医学影像预处理",
        "model_inference": "模型推理",
        "result_building": "构建结果矩阵",
        "output_generated": "结果文件已生成",
        "uploading_artifacts": "保存结果文件",
        "saving_result": "登记分析结果",
        "completed": "分析完成",
        "failed": "分析失败",
        "cancelled": "任务已取消",
    }

    @classmethod
    def get_progress(
            cls,
            db: Session,
            user: User,
            upload_id: str,
    ) -> WorkflowProgressResponse:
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

        upload_progress = min(
            int(upload.uploaded_bytes * 100 / upload.total_size),
            100,
        ) if upload.total_size else 0
        if upload.status == UploadStatus.FAILED:
            return cls._response(
                upload,
                upload_progress,
                min(upload_progress // 5, 20),
                "upload_failed",
                upload.error_message or "文件上传失败",
            )
        if upload.status == UploadStatus.PAUSED:
            return cls._response(
                upload,
                upload_progress,
                min(upload_progress // 5, 20),
                "upload_paused",
                f"文件上传已暂停：{upload_progress}%",
            )
        if upload.status != UploadStatus.COMPLETED:
            return cls._response(
                upload,
                upload_progress,
                min(upload_progress // 5, 20),
                "uploading",
                f"文件上传中：{upload_progress}%",
            )

        task = TaskRepository.get_latest_by_upload_and_user(
            db,
            upload.id,
            user.id,
        )
        if task is None:
            return cls._response(
                upload,
                100,
                20,
                "ready_to_submit",
                "文件上传完成，可以提交分析任务",
            )

        result = ResultRepository.get_latest_by_task_db_id(db, task.id)
        overall_progress = (
            100 if task.stage == "completed"
            else min(20 + round(task.progress * 0.8), 99)
        )
        downloadable = bool(result and result.artifact_path)
        return WorkflowProgressResponse(
            upload_id=upload.upload_id,
            overall_progress=overall_progress,
            stage=task.stage,
            stage_label=cls.stage_labels.get(task.stage, task.stage),
            message=task.stage_message or "任务处理中",
            upload_status=upload.status,
            upload_progress=100,
            task_id=task.task_id,
            task_status=task.status,
            task_progress=task.progress,
            result_id=result.result_id if result else None,
            downloadable=downloadable,
            download_url=(
                f"{settings.api_v1_prefix}/results/"
                f"{result.result_id}/download"
                if downloadable else None
            ),
        )

    @classmethod
    def _response(
            cls,
            upload,
            upload_progress: int,
            overall_progress: int,
            stage: str,
            message: str,
    ) -> WorkflowProgressResponse:
        return WorkflowProgressResponse(
            upload_id=upload.upload_id,
            overall_progress=overall_progress,
            stage=stage,
            stage_label=cls.stage_labels[stage],
            message=message,
            upload_status=upload.status,
            upload_progress=upload_progress,
        )
