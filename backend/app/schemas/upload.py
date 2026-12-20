from datetime import datetime

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator


class UploadCreateRequest(BaseModel):

    original_filename: str = Field(
        min_length=1,
        max_length=500,
    )
    content_type: str = Field(
        min_length=1,
        max_length=100,
    )
    total_size: int = Field(
        gt=0,
    )
    chunk_size: int | None = Field(
        default=None,
        gt=0,
    )
    sha256: str | None = None

    @field_validator("sha256")
    @classmethod
    def validate_sha256(
            cls,
            value: str | None,
    ) -> str | None:
        if value is None:
            return None

        value = value.strip().lower()
        if not value:
            return None

        if len(value) != 64 or any(
                char not in "0123456789abcdef"
                for char in value
        ):
            raise ValueError("sha256必须是64位十六进制字符串")

        return value


class UploadRenameRequest(BaseModel):
    name: str = Field(min_length=1, max_length=500)


class UploadResponse(BaseModel):

    upload_id: str
    original_filename: str
    content_type: str
    total_size: int
    chunk_size: int
    total_chunks: int
    uploaded_chunks: list[int]
    uploaded_chunks_count: int
    uploaded_bytes: int
    sha256: str | None = None
    computed_sha256: str | None = None
    status: str
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
    deleted_at: datetime | None = None

    model_config = ConfigDict(
        from_attributes=True,
    )


class AdminUploadResponse(UploadResponse):
    user_id: int
    username: str


class AdminUploadListData(BaseModel):
    items: list[AdminUploadResponse]
    total: int
    page: int
    page_size: int


class UploadChunkResponse(BaseModel):

    upload_id: str
    chunk_index: int
    uploaded_chunks: list[int]
    uploaded_chunks_count: int
    uploaded_bytes: int
    status: str


class UploadCompleteResponse(BaseModel):

    upload_id: str
    status: str
    total_size: int
    uploaded_bytes: int
    sha256: str | None = None
    computed_sha256: str
    completed_at: datetime | None = None


class UploadListData(BaseModel):

    items: list[UploadResponse]
    total: int
    page: int
    page_size: int
