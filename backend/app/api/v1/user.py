from fastapi import APIRouter
from fastapi import Depends

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.user import UserResponse
from app.utils.response import ResponseUtil


router = APIRouter(

    prefix="/users",
    tags=["User"]

)


@router.get("/me")
async def get_current_login_user(

        user: User = Depends(get_current_user)

):

    return ResponseUtil.success(

        data=UserResponse.model_validate(user).model_dump(),
        message="获取用户信息成功"

    )
