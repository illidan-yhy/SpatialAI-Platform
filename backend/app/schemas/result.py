from datetime import datetime
from typing import Any

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator


class ResultCreateRequest(BaseModel):

    task_id: str = Field(
        min_length=1,
        max_length=80,
    )
    result_name: str | None = Field(
        default=None,
        max_length=255,
    )
    result_type: str = Field(
        default="json",
        min_length=1,
        max_length=50,
    )
    result_json: dict[str, Any] | None = None
    artifact_path: str | None = Field(
        default=None,
        max_length=1000,
    )
    file_size: int | None = Field(
        default=None,
        ge=0,
    )
    mime_type: str | None = Field(
        default=None,
        max_length=100,
    )
    error_message: str | None = None

    @field_validator("result_name", "artifact_path", "mime_type", "error_message")
    @classmethod
    def normalize_optional_string(
            cls,
            value: str | None,
    ) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("result_type")
    @classmethod
    def normalize_result_type(
            cls,
            value: str,
    ) -> str:
        return value.strip().lower()


class ResultResponse(BaseModel):

    result_id: str
    task_id: str
    upload_id: str
    result_name: str | None = None
    result_type: str
    status: str
    result_json: dict[str, Any] | None = None
    has_artifact: bool
    file_size: int | None = None
    mime_type: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    model_config = ConfigDict(
        from_attributes=True,
    )


class ResultListData(BaseModel):

    items: list[ResultResponse]
    total: int
    page: int
    page_size: int
