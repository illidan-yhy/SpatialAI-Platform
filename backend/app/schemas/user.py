from datetime import datetime

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class UserResponse(BaseModel):

    id: int
    username: str
    nickname: str | None = None
    email: str | None = None
    avatar: str | None = None
    is_active: bool
    is_admin: bool
    last_login: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class UserCreate(BaseModel):

    username: str = Field(
        min_length=3,
        max_length=50
    )
    password: str = Field(
        min_length=6,
        max_length=72
    )
    nickname: str | None = Field(
        default=None,
        max_length=100
    )
    email: str | None = Field(
        default=None,
        max_length=255
    )
    avatar: str | None = Field(
        default=None,
        max_length=500
    )
    is_active: bool = True
    is_admin: bool = False


class UserUpdate(BaseModel):

    nickname: str | None = Field(
        default=None,
        max_length=100
    )
    email: str | None = Field(
        default=None,
        max_length=255
    )
    avatar: str | None = Field(
        default=None,
        max_length=500
    )
    is_active: bool | None = None
    is_admin: bool | None = None


class UserPasswordReset(BaseModel):

    password: str = Field(
        min_length=6,
        max_length=72
    )


class AdminSelfPasswordChange(BaseModel):

    current_password: str = Field(
        min_length=1,
        max_length=72
    )
    new_password: str = Field(
        min_length=6,
        max_length=72
    )


class UserListData(BaseModel):

    items: list[UserResponse]
    total: int
    page: int
    page_size: int
