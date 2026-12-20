from __future__ import annotations

import argparse
from getpass import getpass
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import User
from app.repositories.user_repository import UserRepository


DEFAULT_USERNAME = "admin"
DEFAULT_NICKNAME = "管理员"
DEFAULT_EMAIL = "admin@example.com"


def create_or_update_admin(
        db: Session,
        username: str,
        password: str,
        nickname: str,
        email: str | None
) -> User:
    user = UserRepository.get_by_username(
        db,
        username
    )

    password_hash = hash_password(password)

    if user is None:
        user = User(
            username=username,
            password_hash=password_hash,
            nickname=nickname,
            email=email,
            is_active=True,
            is_admin=True,
        )
        db.add(user)
    else:
        user.password_hash = password_hash
        user.nickname = nickname
        user.email = email
        user.is_active = True
        user.is_admin = True
        user.updated_at = datetime.now()
        db.add(user)

    db.commit()
    db.refresh(user)
    return user


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="创建或更新初始管理员账号"
    )
    parser.add_argument(
        "--username",
        default=DEFAULT_USERNAME,
        help=f"管理员用户名，默认：{DEFAULT_USERNAME}"
    )
    parser.add_argument(
        "--password",
        default=None,
        help="未指定时安全提示输入管理员密码"
    )
    parser.add_argument(
        "--nickname",
        default=DEFAULT_NICKNAME,
        help=f"管理员昵称，默认：{DEFAULT_NICKNAME}"
    )
    parser.add_argument(
        "--email",
        default=DEFAULT_EMAIL,
        help=f"管理员邮箱，默认：{DEFAULT_EMAIL}；传空字符串可不设置邮箱"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    email = args.email or None
    password = args.password if args.password is not None else getpass("管理员密码: ")
    if not password.strip():
        raise SystemExit("管理员密码不能为空")

    with SessionLocal() as db:
        user = create_or_update_admin(
            db=db,
            username=args.username,
            password=password,
            nickname=args.nickname,
            email=email,
        )

    print("管理员账号已创建或更新")
    print(f"id: {user.id}")
    print(f"username: {user.username}")
    print(f"nickname: {user.nickname}")
    print(f"email: {user.email}")
    print(f"is_active: {user.is_active}")
    print(f"is_admin: {user.is_admin}")


if __name__ == "__main__":
    main()
