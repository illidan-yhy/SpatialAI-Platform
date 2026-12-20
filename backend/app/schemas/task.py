from datetime import datetime
from typing import Any

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator


class TaskCreateRequest(BaseModel):

    upload_id: str = Field(
        min_length=1,
        max_length=80,
    )
    task_type: str = Field(
        default="spatial_omics_pipeline",
        min_length=1,
        max_length=50,
    )
    model_name: str | None = Field(
        default=None,
        max_length=100,
    )
    parameters: dict[str, Any] = Field(
        default_factory=dict,
    )

    @field_validator("task_type")
    @classmethod
    def normalize_task_type(
            cls,
            value: str,
    ) -> str:
        return value.strip().lower()

    @field_validator("model_name")
    @classmethod
    def normalize_model_name(
            cls,
            value: str | None,
    ) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class TaskResponse(BaseModel):

    task_id: str
    upload_id: str
    original_filename: str | None = None
    task_type: str
    model_name: str | None = None
    status: str
    progress: int
    stage: str
    stage_message: str | None = None
    parameters: dict[str, Any]
    error_message: str | None = None
    worker_id: str | None = None
    attempt_count: int = 0
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    cancelled_at: datetime | None = None

    model_config = ConfigDict(
        from_attributes=True,
    )


class TaskListData(BaseModel):

    items: list[TaskResponse]
    total: int
    page: int
    page_size: int


class AdminTaskResponse(TaskResponse):
    user_id: int
    username: str


class AdminTaskListData(BaseModel):
    items: list[AdminTaskResponse]
    total: int
    page: int
    page_size: int
