from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings


MAX_BCRYPT_PASSWORD_BYTES = 72


def _password_bytes(password: str) -> bytes:
    password_data = password.encode("utf-8")

    if len(password_data) > MAX_BCRYPT_PASSWORD_BYTES:
        raise ValueError("密码长度不能超过72字节")

    return password_data


def hash_password(password: str) -> str:
    """
    加密密码
    """

    return bcrypt.hashpw(
        _password_bytes(password),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(
        plain_password: str,
        hashed_password: str
) -> bool:
    """
    验证密码是否正确
    """

    try:
        return bcrypt.checkpw(
            _password_bytes(plain_password),
            hashed_password.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def create_access_token(
        data: dict[str, Any]
) -> str:
    """
    创建JWT Token
    """

    # 复制一份数据
    to_encode = data.copy()

    # 设置过期时间
    expire = datetime.now(
        timezone.utc
    ) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    # 写入JWT Payload
    to_encode.update(
        {"exp": expire}
    )

    # 生成Token
    token = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    return token


def verify_access_token(
        token: str
) -> dict[str, Any] | None:
    """
    验证Token是否合法
    """

    try:

        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )

        return payload

    except JWTError:

        return None


def get_subject_from_token(
        token: str
) -> str | None:
    """
    从Token中获取主体ID
    """

    payload = verify_access_token(token)

    if payload is None:
        return None

    subject = payload.get("sub")

    if subject is None:
        return None

    return str(subject)
