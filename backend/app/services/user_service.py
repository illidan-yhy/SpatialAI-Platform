from fastapi import HTTPException
from fastapi import status
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.core.security import verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate
from app.schemas.user import UserListData
from app.schemas.user import UserPasswordReset
from app.schemas.user import AdminSelfPasswordChange
from app.schemas.user import UserResponse
from app.schemas.user import UserUpdate
from app.services.wallet_service import WalletService


class UserService:

    @staticmethod
    def get_user_by_id(
            db: Session,
            user_id: int
    ) -> User | None:
        return UserRepository.get_by_id(
            db,
            user_id
        )

    @staticmethod
    def get_user_by_username(
            db: Session,
            username: str
    ) -> User | None:
        return UserRepository.get_by_username(
            db,
            username
        )

    @staticmethod
    def get_user_or_404(
            db: Session,
            user_id: int
    ) -> User:
        user = UserService.get_user_by_id(
            db,
            user_id
        )

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )

        return user

    @staticmethod
    def is_active(user: User) -> bool:
        return user.is_active

    @staticmethod
    def to_response(user: User) -> UserResponse:
        return UserResponse.model_validate(user)

    @staticmethod
    def create_user(
            db: Session,
            user_create: UserCreate
    ) -> User:
        username = user_create.username.strip()
        UserService._validate_username(username)
        email = UserService._normalize_optional_string(
            user_create.email
        )

        if UserRepository.get_by_username(
                db,
                username
        ) is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已存在"
            )

        if email and UserRepository.get_by_email(
                db,
                email
        ) is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已存在"
            )

        user = User(
            username=username,
            password_hash=hash_password(user_create.password),
            nickname=UserService._normalize_optional_string(
                user_create.nickname
            ),
            email=email,
            avatar=UserService._normalize_optional_string(
                user_create.avatar
            ),
            is_active=user_create.is_active,
            is_admin=user_create.is_admin,
        )

        try:
            db.add(user)
            db.flush()
            WalletService.create_wallet(db, user.id)
            db.commit()
            db.refresh(user)
            return user
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def list_users(
            db: Session,
            page: int,
            page_size: int,
            keyword: str | None = None,
            is_active: bool | None = None,
            is_admin: bool | None = None
    ) -> UserListData:
        page = max(page, 1)
        page_size = min(
            max(page_size, 1),
            100
        )
        offset = (page - 1) * page_size
        keyword = UserService._normalize_optional_string(
            keyword
        )

        users = UserRepository.list_users(
            db,
            offset=offset,
            limit=page_size,
            keyword=keyword,
            is_active=is_active,
            is_admin=is_admin,
        )
        total = UserRepository.count_users(
            db,
            keyword=keyword,
            is_active=is_active,
            is_admin=is_admin,
        )

        return UserListData(
            items=[
                UserService.to_response(user)
                for user in users
            ],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    def update_user(
            db: Session,
            target_user: User,
            user_update: UserUpdate,
            current_admin: User
    ) -> User:
        update_data = user_update.model_dump(
            exclude_unset=True
        )

        if "email" in update_data:
            email = UserService._normalize_optional_string(
                update_data["email"]
            )
            if email:
                existing_user = UserRepository.get_by_email(
                    db,
                    email
                )
                if existing_user and existing_user.id != target_user.id:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="邮箱已存在"
                    )
            target_user.email = email

        if "nickname" in update_data:
            target_user.nickname = UserService._normalize_optional_string(
                update_data["nickname"]
            )

        if "avatar" in update_data:
            target_user.avatar = UserService._normalize_optional_string(
                update_data["avatar"]
            )

        if "is_active" in update_data:
            UserService._validate_active_change(
                db,
                target_user,
                current_admin,
                update_data["is_active"]
            )
            target_user.is_active = update_data["is_active"]

        if "is_admin" in update_data:
            UserService._validate_admin_change(
                db,
                target_user,
                current_admin,
                update_data["is_admin"]
            )
            target_user.is_admin = update_data["is_admin"]

        return UserRepository.update_user(
            db,
            target_user
        )

    @staticmethod
    def reset_password(
            db: Session,
            target_user: User,
            password_reset: UserPasswordReset,
            current_admin: User,
    ) -> User:
        if target_user.id == current_admin.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="修改本人密码请使用管理员本人密码修改接口"
            )
        if target_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="不能重置其他管理员的密码"
            )
        target_user.password_hash = hash_password(
            password_reset.password
        )
        return UserRepository.update_user(
            db,
            target_user
        )

    @staticmethod
    def change_admin_own_password(
            db: Session,
            current_admin: User,
            password_change: AdminSelfPasswordChange,
    ) -> User:
        if not verify_password(
                password_change.current_password,
                current_admin.password_hash,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="当前密码错误"
            )
        if verify_password(
                password_change.new_password,
                current_admin.password_hash,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="新密码不能与当前密码相同"
            )
        current_admin.password_hash = hash_password(
            password_change.new_password
        )
        return UserRepository.update_user(db, current_admin)

    @staticmethod
    def set_active(
            db: Session,
            target_user: User,
            current_admin: User,
            is_active: bool
    ) -> User:
        update_data = UserUpdate(
            is_active=is_active
        )
        return UserService.update_user(
            db,
            target_user,
            update_data,
            current_admin
        )

    @staticmethod
    def set_admin(
            db: Session,
            target_user: User,
            current_admin: User,
            is_admin: bool
    ) -> User:
        update_data = UserUpdate(
            is_admin=is_admin
        )
        return UserService.update_user(
            db,
            target_user,
            update_data,
            current_admin
        )

    @staticmethod
    def _validate_username(
            username: str
    ) -> None:
        if len(username) < 3 or len(username) > 50:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名长度必须在3到50个字符之间"
            )

    @staticmethod
    def _normalize_optional_string(
            value: str | None
    ) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            return None

        return value

    @staticmethod
    def _validate_active_change(
            db: Session,
            target_user: User,
            current_admin: User,
            is_active: bool
    ) -> None:
        if not is_active and target_user.id == current_admin.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不能禁用当前登录的管理员"
            )

        if not is_active and target_user.is_admin:
            UserService._ensure_not_last_active_admin(db)

    @staticmethod
    def _validate_admin_change(
            db: Session,
            target_user: User,
            current_admin: User,
            is_admin: bool
    ) -> None:
        if not is_admin and target_user.id == current_admin.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不能取消当前登录管理员的管理员权限"
            )

        if not is_admin and target_user.is_admin and target_user.is_active:
            UserService._ensure_not_last_active_admin(db)

    @staticmethod
    def _ensure_not_last_active_admin(
            db: Session
    ) -> None:
        if UserRepository.count_active_admins(db) <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不能操作最后一个启用的管理员"
            )
