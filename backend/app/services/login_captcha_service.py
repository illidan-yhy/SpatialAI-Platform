import base64
import hashlib
import hmac
import secrets
from datetime import datetime
from datetime import timedelta
from io import BytesIO
from uuid import uuid4

from PIL import Image
from PIL import ImageDraw
from PIL import ImageFont
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.login_captcha import LoginCaptcha
from app.repositories.login_captcha_repository import LoginCaptchaRepository
from app.schemas.auth import LoginCaptchaResponse


class LoginCaptchaService:

    @staticmethod
    def create(db: Session) -> LoginCaptchaResponse:
        captcha_id = f"cap_{uuid4().hex}"
        code = "".join(
            str(secrets.randbelow(10))
            for _ in range(4)
        )
        LoginCaptchaRepository.delete_expired(db)
        LoginCaptchaRepository.create(
            db,
            LoginCaptcha(
                captcha_id=captcha_id,
                code_hash=LoginCaptchaService._hash_code(captcha_id, code),
                expires_at=(
                    datetime.now()
                    + timedelta(seconds=settings.login_captcha_expire_seconds)
                ),
            ),
        )
        return LoginCaptchaResponse(
            captcha_id=captcha_id,
            image_base64=LoginCaptchaService._render_data_url(code),
            expires_in=settings.login_captcha_expire_seconds,
        )

    @staticmethod
    def verify_and_consume(
            db: Session,
            captcha_id: str,
            captcha_code: str,
    ) -> bool:
        captcha = LoginCaptchaRepository.consume(db, captcha_id.strip())
        if captcha is None or captcha.expires_at < datetime.now():
            return False
        expected = LoginCaptchaService._hash_code(
            captcha.captcha_id,
            captcha_code.strip(),
        )
        return hmac.compare_digest(captcha.code_hash, expected)

    @staticmethod
    def _hash_code(captcha_id: str, code: str) -> str:
        payload = f"{captcha_id}:{code}".encode("utf-8")
        return hmac.new(
            settings.SECRET_KEY.encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def _render_data_url(code: str) -> str:
        width = settings.login_captcha_width
        height = settings.login_captcha_height
        image = Image.new("RGB", (width, height), (245, 248, 252))
        draw = ImageDraw.Draw(image)

        for _ in range(7):
            draw.line(
                (
                    secrets.randbelow(width),
                    secrets.randbelow(height),
                    secrets.randbelow(width),
                    secrets.randbelow(height),
                ),
                fill=(
                    80 + secrets.randbelow(140),
                    80 + secrets.randbelow(140),
                    80 + secrets.randbelow(140),
                ),
                width=1,
            )
        for _ in range(90):
            x = secrets.randbelow(width)
            y = secrets.randbelow(height)
            draw.point(
                (x, y),
                fill=(
                    secrets.randbelow(180),
                    secrets.randbelow(180),
                    secrets.randbelow(180),
                ),
            )

        try:
            font = ImageFont.load_default(size=30)
        except TypeError:
            font = ImageFont.load_default()
        spacing = width // (len(code) + 1)
        for index, character in enumerate(code):
            x = spacing * (index + 1) - 8 + secrets.randbelow(5)
            y = 4 + secrets.randbelow(7)
            draw.text(
                (x, y),
                character,
                font=font,
                fill=(
                    10 + secrets.randbelow(70),
                    10 + secrets.randbelow(70),
                    10 + secrets.randbelow(70),
                ),
            )

        output = BytesIO()
        image.save(output, format="PNG", optimize=True)
        encoded = base64.b64encode(output.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}"
