from pydantic import BaseModel
from pydantic import Field


class LoginRequest(BaseModel):
    username: str
    password: str
    captcha_id: str = Field(min_length=1, max_length=64)
    captcha_code: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class LoginCaptchaResponse(BaseModel):
    captcha_id: str
    image_base64: str
    expires_in: int


class LoginResponse(BaseModel):

    access_token:str
    token_type:str="bearer"
