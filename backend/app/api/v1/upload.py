from fastapi import APIRouter
from fastapi import Depends
from fastapi import File
from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.upload import UploadCreateRequest
from app.schemas.upload import UploadRenameRequest
from app.services.upload_service import UploadService
from app.services.workflow_progress_service import WorkflowProgressService
from app.utils.response import ResponseUtil


router = APIRouter(
    prefix="/uploads",
    tags=["Uploads"]
)


@router.post("")
async def create_upload(
        upload_create: UploadCreateRequest,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    upload = UploadService.create_upload(
        db,
        user,
        upload_create,
    )
    return ResponseUtil.success(
        data=upload.model_dump(),
        message="创建上传任务成功",
    )


@router.get("")
async def list_uploads(
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    uploads = UploadService.list_uploads(
        db,
        user,
        page,
        page_size,
        status,
    )
    return ResponseUtil.success(
        data=uploads.model_dump(),
        message="获取上传列表成功",
    )


@router.get("/{upload_id}")
async def get_upload_status(
        upload_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    upload = UploadService.get_status(
        db,
        user,
        upload_id,
    )
    return ResponseUtil.success(
        data=upload.model_dump(),
        message="获取上传状态成功",
    )


@router.get("/{upload_id}/workflow-progress")
async def get_workflow_progress(
        upload_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    progress = WorkflowProgressService.get_progress(
        db,
        user,
        upload_id,
    )
    return ResponseUtil.success(
        data=progress.model_dump(),
        message="获取处理进度成功",
    )


@router.put("/{upload_id}/chunks/{chunk_index}")
async def upload_chunk(
        upload_id: str,
        chunk_index: int,
        file: UploadFile = File(...),
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    result = UploadService.upload_chunk(
        db,
        user,
        upload_id,
        chunk_index,
        file,
    )
    return ResponseUtil.success(
        data=result.model_dump(),
        message="上传分片成功",
    )


@router.post("/{upload_id}/complete")
async def complete_upload(
        upload_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    upload = UploadService.complete_upload(
        db,
        user,
        upload_id,
    )
    return ResponseUtil.success(
        data=upload.model_dump(),
        message="上传完成",
    )


@router.post("/{upload_id}/pause")
async def pause_upload(
        upload_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    upload = UploadService.pause_upload(db, user, upload_id)
    return ResponseUtil.success(
        data=upload.model_dump(),
        message="上传已暂停",
    )


@router.post("/{upload_id}/resume")
async def resume_upload(
        upload_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    upload = UploadService.resume_upload(db, user, upload_id)
    return ResponseUtil.success(
        data=upload.model_dump(),
        message="上传已恢复",
    )


@router.delete("/{upload_id}")
async def delete_upload(
        upload_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    upload = UploadService.delete_upload(
        db,
        user,
        upload_id,
    )
    return ResponseUtil.success(
        data=upload.model_dump(),
        message="上传任务已删除",
    )


@router.patch("/{upload_id}/name")
async def rename_upload(
        upload_id: str,
        request: UploadRenameRequest,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    upload = UploadService.rename_upload(
        db,
        user,
        upload_id,
        request,
    )
    return ResponseUtil.success(
        data=upload.model_dump(),
        message="图片名称修改成功",
    )
