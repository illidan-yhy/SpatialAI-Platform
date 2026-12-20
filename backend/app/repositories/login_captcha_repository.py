from datetime import datetime

from sqlalchemy import delete
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.login_captcha import LoginCaptcha


class LoginCaptchaRepository:

    @staticmethod
    def delete_expired(db: Session) -> None:
        db.execute(
            delete(LoginCaptcha).where(
                LoginCaptcha.expires_at < datetime.now(),
            )
        )
        db.commit()

    @staticmethod
    def create(db: Session, captcha: LoginCaptcha) -> LoginCaptcha:
        db.add(captcha)
        db.commit()
        db.refresh(captcha)
        return captcha

    @staticmethod
    def consume(db: Session, captcha_id: str) -> LoginCaptcha | None:
        statement = select(LoginCaptcha).where(
            LoginCaptcha.captcha_id == captcha_id,
        ).with_for_update()
        captcha = db.scalar(statement)
        if captcha is None or captcha.used_at is not None:
            db.rollback()
            return None
        captcha.used_at = datetime.now()
        db.add(captcha)
        db.commit()
        db.refresh(captcha)
        return captcha
