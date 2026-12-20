from datetime import datetime

from pydantic import BaseModel
from pydantic import Field
from pydantic import field_validator


class WalletResponse(BaseModel):
    wallet_id: str
    user_id: int
    available_points: int
    frozen_points: int
    total_recharged_points: int
    total_bonus_points: int
    total_consumed_points: int
    created_at: datetime
    updated_at: datetime


class WalletTransactionResponse(BaseModel):
    transaction_id: str
    transaction_type: str
    available_delta: int
    frozen_delta: int
    available_after: int
    frozen_after: int
    description: str | None = None
    created_at: datetime


class WalletTransactionListData(BaseModel):
    items: list[WalletTransactionResponse]
    total: int
    page: int
    page_size: int


class AdminPointsAdjustmentRequest(BaseModel):
    points: int = Field(description="正数增加积分，负数扣除积分")
    reason: str = Field(min_length=2, max_length=500)

    @field_validator("points")
    @classmethod
    def validate_points(cls, value: int) -> int:
        if value == 0:
            raise ValueError("调整积分不能为0")
        return value

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        return value.strip()
