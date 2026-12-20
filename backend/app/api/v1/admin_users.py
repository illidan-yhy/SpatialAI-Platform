from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_admin_user
from app.models.user import User
from app.schemas.user import UserCreate
from app.schemas.user import AdminSelfPasswordChange
from app.schemas.user import UserPasswordReset
from app.schemas.user import UserUpdate
from app.schemas.wallet import AdminPointsAdjustmentRequest
from app.services.user_service import UserService
from app.services.wallet_service import WalletService
from app.utils.response import ResponseUtil


router = APIRouter(
    prefix="/admin/users",
    tags=["Admin Users"]
)


@router.post("/me/change-password")
async def change_admin_own_password(
        password_change: AdminSelfPasswordChange,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    user = UserService.change_admin_own_password(
        db,
        current_admin,
        password_change,
    )
    return ResponseUtil.success(
        data=UserService.to_response(user).model_dump(),
        message="密码修改成功"
    )


@router.get("")
async def list_users(
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
        is_active: bool | None = None,
        is_admin: bool | None = None,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    users = UserService.list_users(
        db,
        page=page,
        page_size=page_size,
        keyword=keyword,
        is_active=is_active,
        is_admin=is_admin,
    )
    return ResponseUtil.success(
        data=users.model_dump(),
        message="获取用户列表成功"
    )


@router.post("")
async def create_user(
        user_create: UserCreate,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    user = UserService.create_user(
        db,
        user_create
    )
    return ResponseUtil.success(
        data=UserService.to_response(user).model_dump(),
        message="创建用户成功"
    )


@router.get("/{user_id}")
async def get_user(
        user_id: int,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    user = UserService.get_user_or_404(
        db,
        user_id
    )
    return ResponseUtil.success(
        data=UserService.to_response(user).model_dump(),
        message="获取用户详情成功"
    )


@router.patch("/{user_id}")
async def update_user(
        user_id: int,
        user_update: UserUpdate,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    target_user = UserService.get_user_or_404(
        db,
        user_id
    )
    user = UserService.update_user(
        db,
        target_user,
        user_update,
        current_admin
    )
    return ResponseUtil.success(
        data=UserService.to_response(user).model_dump(),
        message="更新用户成功"
    )


@router.post("/{user_id}/reset-password")
async def reset_password(
        user_id: int,
        password_reset: UserPasswordReset,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    target_user = UserService.get_user_or_404(
        db,
        user_id
    )
    user = UserService.reset_password(
        db,
        target_user,
        password_reset,
        current_admin,
    )
    return ResponseUtil.success(
        data=UserService.to_response(user).model_dump(),
        message="重置密码成功"
    )


@router.get("/{user_id}/wallet")
async def get_user_wallet(
        user_id: int,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user),
):
    target_user = UserService.get_user_or_404(db, user_id)
    wallet = WalletService.get_wallet(db, target_user)
    return ResponseUtil.success(
        data=wallet.model_dump(),
        message="获取用户钱包成功",
    )


@router.post("/{user_id}/wallet/adjust")
async def adjust_user_wallet(
        user_id: int,
        request: AdminPointsAdjustmentRequest,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user),
):
    target_user = UserService.get_user_or_404(db, user_id)
    wallet = WalletService.adjust_points(
        db,
        target_user,
        current_admin,
        request.points,
        request.reason,
    )
    return ResponseUtil.success(
        data=wallet.model_dump(),
        message="用户积分调整成功",
    )


@router.post("/{user_id}/activate")
async def activate_user(
        user_id: int,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    target_user = UserService.get_user_or_404(
        db,
        user_id
    )
    user = UserService.set_active(
        db,
        target_user,
        current_admin,
        True
    )
    return ResponseUtil.success(
        data=UserService.to_response(user).model_dump(),
        message="启用用户成功"
    )


@router.post("/{user_id}/deactivate")
async def deactivate_user(
        user_id: int,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    target_user = UserService.get_user_or_404(
        db,
        user_id
    )
    user = UserService.set_active(
        db,
        target_user,
        current_admin,
        False
    )
    return ResponseUtil.success(
        data=UserService.to_response(user).model_dump(),
        message="禁用用户成功"
    )


@router.post("/{user_id}/grant-admin")
async def grant_admin(
        user_id: int,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    target_user = UserService.get_user_or_404(
        db,
        user_id
    )
    user = UserService.set_admin(
        db,
        target_user,
        current_admin,
        True
    )
    return ResponseUtil.success(
        data=UserService.to_response(user).model_dump(),
        message="授予管理员权限成功"
    )


@router.post("/{user_id}/revoke-admin")
async def revoke_admin(
        user_id: int,
        db: Session = Depends(get_db),
        current_admin: User = Depends(get_current_admin_user)
):
    target_user = UserService.get_user_or_404(
        db,
        user_id
    )
    user = UserService.set_admin(
        db,
        target_user,
        current_admin,
        False
    )
    return ResponseUtil.success(
        data=UserService.to_response(user).model_dump(),
        message="取消管理员权限成功"
    )
