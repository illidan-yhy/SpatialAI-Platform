from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from minio import Minio

from app.core.config import settings


MINIO_URI_PREFIX = "minio://"


@dataclass(frozen=True)
class StoredObject:
    bucket: str
    object_name: str

    @property
    def uri(self) -> str:
        return f"{MINIO_URI_PREFIX}{self.bucket}/{self.object_name}"


class ObjectStorageService:
    """Persistent storage facade. Local files remain supported for development."""

    @staticmethod
    def uses_minio() -> bool:
        return settings.upload_default_storage_backend.strip().lower() == "minio"

    @staticmethod
    def client() -> Minio:
        if not settings.s3_endpoint:
            raise RuntimeError("S3_ENDPOINT 未配置")
        return Minio(
            settings.s3_endpoint,
            access_key=settings.s3_access_key,
            secret_key=settings.s3_secret_key,
            secure=settings.s3_secure,
            region=settings.s3_region or None,
        )

    @staticmethod
    def public_client() -> Minio:
        endpoint = settings.s3_public_endpoint or settings.s3_endpoint
        if not endpoint:
            raise RuntimeError("S3_PUBLIC_ENDPOINT/S3_ENDPOINT 未配置")
        return Minio(
            endpoint,
            access_key=settings.s3_access_key,
            secret_key=settings.s3_secret_key,
            secure=(
                settings.s3_public_secure
                if settings.s3_public_endpoint
                else settings.s3_secure
            ),
            region=settings.s3_region or None,
        )

    @staticmethod
    def ensure_bucket(bucket: str) -> None:
        client = ObjectStorageService.client()
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket)

    @staticmethod
    def upload_file(
            local_path: Path,
            bucket: str,
            object_name: str,
            content_type: str = "application/octet-stream",
    ) -> str:
        ObjectStorageService.ensure_bucket(bucket)
        ObjectStorageService.client().fput_object(
            bucket,
            object_name,
            str(local_path),
            content_type=content_type,
        )
        return StoredObject(bucket, object_name).uri

    @staticmethod
    def download_file(uri: str, destination: Path) -> Path:
        stored = ObjectStorageService.parse_uri(uri)
        destination.parent.mkdir(parents=True, exist_ok=True)
        ObjectStorageService.client().fget_object(
            stored.bucket,
            stored.object_name,
            str(destination),
        )
        return destination

    @staticmethod
    def delete(uri: str | None) -> None:
        if not uri or not ObjectStorageService.is_minio_uri(uri):
            return
        stored = ObjectStorageService.parse_uri(uri)
        ObjectStorageService.client().remove_object(
            stored.bucket,
            stored.object_name,
        )

    @staticmethod
    def presigned_download_url(uri: str) -> str:
        from datetime import timedelta

        stored = ObjectStorageService.parse_uri(uri)
        return ObjectStorageService.public_client().presigned_get_object(
            stored.bucket,
            stored.object_name,
            expires=timedelta(seconds=settings.s3_presigned_expiry_seconds),
            response_headers={
                "response-content-disposition": (
                    "attachment; filename*=UTF-8''"
                    + quote(Path(stored.object_name).name)
                )
            },
        )

    @staticmethod
    def is_minio_uri(value: str | None) -> bool:
        return bool(value and value.startswith(MINIO_URI_PREFIX))

    @staticmethod
    def parse_uri(uri: str) -> StoredObject:
        if not ObjectStorageService.is_minio_uri(uri):
            raise ValueError("不是合法的 MinIO URI")
        value = uri[len(MINIO_URI_PREFIX):]
        bucket, separator, object_name = value.partition("/")
        if not separator or not bucket or not object_name:
            raise ValueError("MinIO URI 缺少 bucket 或 object key")
        return StoredObject(bucket=bucket, object_name=object_name)
