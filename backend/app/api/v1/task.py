from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.task import TaskCreateRequest
from app.services.task_service import TaskService
from app.utils.response import ResponseUtil


router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)


@router.post("")
async def create_task(
        task_create: TaskCreateRequest,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    task = TaskService.create_task(
        db,
        user,
        task_create,
    )
    return ResponseUtil.success(
        data=task.model_dump(),
        message="创建空间组学分析任务成功",
    )


@router.get("")
async def list_tasks(
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        upload_id: str | None = None,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    tasks = TaskService.list_tasks(
        db,
        user,
        page,
        page_size,
        status,
        upload_id,
    )
    return ResponseUtil.success(
        data=tasks.model_dump(),
        message="获取任务列表成功",
    )


@router.get("/{task_id}")
async def get_task(
        task_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    task = TaskService.get_task(
        db,
        user,
        task_id,
    )
    return ResponseUtil.success(
        data=task.model_dump(),
        message="获取任务详情成功",
    )


@router.post("/{task_id}/cancel")
async def cancel_task(
        task_id: str,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user)
):
    task = TaskService.cancel_task(
        db,
        user,
        task_id,
    )
    return ResponseUtil.success(
        data=task.model_dump(),
        message="任务已取消",
    )
