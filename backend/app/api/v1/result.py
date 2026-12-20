from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from fastapi.responses import FileResponse
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.config import settings
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services.result_service import ResultService
from app.utils.response import ResponseUtil


router = APIRouter(
    prefix="/results",
    tags=["Results"]
)

task_result_router = APIRouter(
    prefix="/tasks",
    tags=["Results"]
)


@router.get("")
async def list_results(
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        task_id: str | None = None,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    results = ResultService.list_results(
        db,
        user,
        page,
        page_size,
        status,
        task_id,
    )
    return ResponseUtil.success(
        data=results.model_dump(),
        message="获取结果列表成功",
    )


@router.get("/{result_id}")
async def get_result(
        result_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    result = ResultService.get_result(
        db,
        user,
        result_id,
    )
    return ResponseUtil.success(
        data=result.model_dump(),
        message="获取结果详情成功",
    )


@router.get("/{result_id}/download")
async def download_result_artifact(
        result_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    url = ResultService.get_artifact_url(db, user, result_id)
    if url:
        return RedirectResponse(url=url, status_code=307)
    path = ResultService.get_artifact_path(
        db,
        user,
        result_id,
    )
    return FileResponse(
        path=path,
        media_type="application/octet-stream",
        filename=path.name,
    )


@router.post("/{result_id}/download-link")
async def create_result_download_link(
        result_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    url = ResultService.get_artifact_url(db, user, result_id)
    if not url:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="本地存储模式不支持浏览器直链下载",
        )
    return ResponseUtil.success(
        data={
            "download_url": url,
            "expires_in": settings.s3_presigned_expiry_seconds,
        },
        message="获取浏览器下载链接成功",
    )


@router.delete("/{result_id}")
async def delete_result(
        result_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    result = ResultService.delete_result(
        db,
        user,
        result_id,
    )
    return ResponseUtil.success(
        data=result.model_dump(),
        message="结果已删除",
    )


@task_result_router.get("/{task_id}/result")
async def get_task_result(
        task_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    result = ResultService.get_task_result(
        db,
        user,
        task_id,
    )
    return ResponseUtil.success(
        data=result.model_dump(),
        message="获取任务结果成功",
    )
