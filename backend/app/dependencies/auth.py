from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_subject_from_token
from app.db.session import get_db
from app.models.user import User
from app.services.user_service import UserService


# Swagger中的Authorize按钮会使用这里
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.api_v1_prefix}/auth/login"
)


def credentials_exception(
        detail: str = "Token无效"
) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
        token: str = Depends(oauth2_scheme),
        db: Session = Depends(get_db)
) -> User:
    subject = get_subject_from_token(token)

    if subject is None:
        raise credentials_exception()

    try:
        user_id = int(subject)
    except ValueError:
        raise credentials_exception()

    user = UserService.get_user_by_id(
        db,
        user_id
    )

    if user is None:
        raise credentials_exception(
            detail="用户不存在"
        )

    if not UserService.is_active(user):
        raise credentials_exception(
            detail="用户已被禁用"
        )

    return user


async def get_current_admin_user(
        user: User = Depends(get_current_user)
) -> User:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )

    return user
