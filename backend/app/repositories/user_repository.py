from datetime import datetime

from sqlalchemy import func
from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:

    @staticmethod
    def get_by_id(
            db: Session,
            user_id: int
    ) -> User | None:
        statement = select(User).where(
            User.id == user_id
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_username(
            db: Session,
            username: str
    ) -> User | None:
        statement = select(User).where(
            User.username == username
        )
        return db.scalar(statement)

    @staticmethod
    def get_by_email(
            db: Session,
            email: str
    ) -> User | None:
        statement = select(User).where(
            User.email == email
        )
        return db.scalar(statement)

    @staticmethod
    def list_users(
            db: Session,
            offset: int,
            limit: int,
            keyword: str | None = None,
            is_active: bool | None = None,
            is_admin: bool | None = None
    ) -> list[User]:
        statement = select(User)
        statement = UserRepository._apply_filters(
            statement,
            keyword,
            is_active,
            is_admin
        )
        statement = statement.order_by(
            User.id.asc()
        ).offset(
            offset
        ).limit(
            limit
        )
        return list(db.scalars(statement).all())

    @staticmethod
    def count_users(
            db: Session,
            keyword: str | None = None,
            is_active: bool | None = None,
            is_admin: bool | None = None
    ) -> int:
        statement = select(func.count()).select_from(User)
        statement = UserRepository._apply_filters(
            statement,
            keyword,
            is_active,
            is_admin
        )
        return db.scalar(statement) or 0

    @staticmethod
    def create_user(
            db: Session,
            user: User
    ) -> User:
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update_user(
            db: Session,
            user: User
    ) -> User:
        user.updated_at = datetime.now()
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update_last_login(
            db: Session,
            user: User
    ) -> User:
        user.last_login = datetime.now()
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def count_active_admins(
            db: Session
    ) -> int:
        statement = select(func.count()).select_from(User).where(
            User.is_active.is_(True),
            User.is_admin.is_(True)
        )
        return db.scalar(statement) or 0

    @staticmethod
    def _apply_filters(
            statement,
            keyword: str | None = None,
            is_active: bool | None = None,
            is_admin: bool | None = None
    ):
        if keyword:
            like_keyword = f"%{keyword}%"
            statement = statement.where(
                or_(
                    User.username.ilike(like_keyword),
                    User.nickname.ilike(like_keyword),
                    User.email.ilike(like_keyword),
                )
            )

        if is_active is not None:
            statement = statement.where(
                User.is_active.is_(is_active)
            )

        if is_admin is not None:
            statement = statement.where(
                User.is_admin.is_(is_admin)
            )

        return statement
