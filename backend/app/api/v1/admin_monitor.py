import logging

from fastapi import APIRouter
from fastapi import Depends
from fastapi.responses import FileResponse
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_admin_user
from app.models.user import User
from app.services.admin_monitor_service import AdminMonitorService
from app.utils.response import ResponseUtil


router = APIRouter(prefix="/admin", tags=["Admin Monitor"])
logger = logging.getLogger(__name__)


@router.get("/uploads")
async def list_all_uploads(
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        user_id: int | None = None,
        keyword: str | None = None,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user),
):
    data = AdminMonitorService.list_uploads(
        db, page, page_size, status, user_id, keyword
    )
    return ResponseUtil.success(
        data=data.model_dump(),
        message="获取全部用户上传文件成功",
    )


@router.delete("/uploads/{upload_id}")
async def delete_user_upload(
        upload_id: str,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user),
):
    upload = AdminMonitorService.delete_upload(db, upload_id)
    return ResponseUtil.success(
        data=upload.model_dump(),
        message="管理员删除上传文件成功",
    )


@router.get("/uploads/{upload_id}/download")
async def download_user_upload(
        upload_id: str,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user),
):
    upload, path, url = AdminMonitorService.get_download_location(db, upload_id)
    logger.info(
        "管理员下载用户原始上传文件: admin_id=%s upload_id=%s owner_id=%s",
        current_admin.id,
        upload.upload_id,
        upload.user_id,
    )
    if url:
        return RedirectResponse(url=url, status_code=307)
    return FileResponse(
        path=path,
        media_type="application/octet-stream",
        filename=upload.original_filename,
    )


@router.get("/tasks")
async def list_all_tasks(
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        user_id: int | None = None,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user),
):
    data = AdminMonitorService.list_tasks(
        db, page, page_size, status, user_id
    )
    return ResponseUtil.success(
        data=data.model_dump(),
        message="获取全部用户任务成功",
    )
