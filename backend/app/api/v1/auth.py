from fastapi import APIRouter
from fastapi import Depends
from fastapi import Response
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.db.session import get_db
from app.schemas.auth import LoginRequest, LoginResponse
from app.services.login_captcha_service import LoginCaptchaService
from app.services.auth_service import AuthService
from app.utils.response import ResponseUtil


router = APIRouter(
    prefix="/auth",
    tags=["Auth"]
)


@router.get("/captcha")
async def get_login_captcha(
        response: Response,
        db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    captcha = LoginCaptchaService.create(db)
    return ResponseUtil.success(
        data=captcha.model_dump(),
        message="获取验证码成功",
    )


@router.post("/login")
async def login(
        login_data: LoginRequest,
        db: Session = Depends(get_db)
):
    if not LoginCaptchaService.verify_and_consume(
            db,
            login_data.captcha_id,
            login_data.captcha_code,
    ):
        return ResponseUtil.fail(
            message="验证码错误或已失效，请刷新后重试",
            code=400,
        )

    user = AuthService.authenticate_user(
        db,
        login_data.username,
        login_data.password
    )

    if user is None:
        return ResponseUtil.fail(
            message="用户名或者密码错误",
            code=401
        )

    token = create_access_token(
        data={
            "sub": str(user.id),
            "username": user.username,
            "is_admin": user.is_admin,
        }
    )

    return ResponseUtil.success(
        data=LoginResponse(
            access_token=token
        ).model_dump(),
        message="登录成功"
    )
