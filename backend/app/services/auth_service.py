from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.user_service import UserService


class AuthService:

    @staticmethod
    def authenticate_user(
            db: Session,
            username: str,
            password: str
    ) -> User | None:
        user = UserRepository.get_by_username(
            db,
            username
        )

        if user is None:
            return None

        if not UserService.is_active(user):
            return None

        if not verify_password(
                password,
                user.password_hash
        ):
            return None

        return UserRepository.update_last_login(
            db,
            user
        )
