import hashlib
import shutil
from pathlib import Path

from fastapi import HTTPException
from fastapi import UploadFile
from fastapi import status

from app.core.config import settings
from app.models.upload import Upload


class LocalFileStorageService:

    block_size = 1024 * 1024

    @staticmethod
    def upload_root() -> Path:
        root = Path(settings.upload_root_dir).resolve()
        root.mkdir(parents=True, exist_ok=True)
        return root

    @staticmethod
    def get_chunk_dir(upload_id: str) -> Path:
        return LocalFileStorageService._safe_path(
            settings.upload_temp_dir_name,
            upload_id,
        )

    @staticmethod
    def get_chunk_path(
            upload_id: str,
            chunk_index: int,
    ) -> Path:
        return LocalFileStorageService.get_chunk_dir(upload_id) / (
            f"{chunk_index:06d}.part"
        )

    @staticmethod
    def get_final_dir(
            user_id: int,
            upload_id: str,
    ) -> Path:
        return LocalFileStorageService._safe_path(
            settings.upload_final_dir_name,
            str(user_id),
            upload_id,
        )

    @staticmethod
    def get_final_path(
            user_id: int,
            upload_id: str,
            stored_filename: str,
    ) -> Path:
        return LocalFileStorageService.get_final_dir(
            user_id,
            upload_id,
        ) / stored_filename

    @staticmethod
    def save_chunk(
            upload_file: UploadFile,
            upload_id: str,
            chunk_index: int,
            expected_size: int,
    ) -> int:
        chunk_dir = LocalFileStorageService.get_chunk_dir(upload_id)
        chunk_dir.mkdir(parents=True, exist_ok=True)
        chunk_path = LocalFileStorageService.get_chunk_path(
            upload_id,
            chunk_index,
        )
        temp_path = chunk_path.with_suffix(".part.tmp")

        written = 0
        try:
            with temp_path.open("wb") as output:
                while True:
                    block = upload_file.file.read(
                        LocalFileStorageService.block_size
                    )
                    if not block:
                        break
                    written += len(block)
                    if written > expected_size:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="分片大小超过预期",
                        )
                    output.write(block)

            if written != expected_size:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="分片大小与预期不一致",
                )

            temp_path.replace(chunk_path)
            return written
        except HTTPException:
            if temp_path.exists():
                temp_path.unlink()
            raise
        except Exception as exc:
            if temp_path.exists():
                temp_path.unlink()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="保存分片失败",
            ) from exc

    @staticmethod
    def chunk_exists(
            upload_id: str,
            chunk_index: int,
    ) -> bool:
        return LocalFileStorageService.get_chunk_path(
            upload_id,
            chunk_index,
        ).exists()

    @staticmethod
    def merge_chunks(upload: Upload) -> tuple[Path, str]:
        final_dir = LocalFileStorageService.get_final_dir(
            upload.user_id,
            upload.upload_id,
        )
        final_dir.mkdir(parents=True, exist_ok=True)
        final_path = LocalFileStorageService.get_final_path(
            upload.user_id,
            upload.upload_id,
            upload.stored_filename,
        )
        temp_path = final_path.with_suffix(final_path.suffix + ".tmp")
        digest = hashlib.sha256()

        try:
            with temp_path.open("wb") as output:
                for chunk_index in range(upload.total_chunks):
                    chunk_path = LocalFileStorageService.get_chunk_path(
                        upload.upload_id,
                        chunk_index,
                    )
                    if not chunk_path.exists():
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"缺少分片: {chunk_index}",
                        )
                    with chunk_path.open("rb") as chunk_file:
                        while True:
                            block = chunk_file.read(
                                LocalFileStorageService.block_size
                            )
                            if not block:
                                break
                            digest.update(block)
                            output.write(block)

            temp_path.replace(final_path)
            return final_path, digest.hexdigest()
        except HTTPException:
            if temp_path.exists():
                temp_path.unlink()
            raise
        except Exception as exc:
            if temp_path.exists():
                temp_path.unlink()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="合并文件失败",
            ) from exc

    @staticmethod
    def delete_chunks(upload_id: str) -> None:
        chunk_dir = LocalFileStorageService.get_chunk_dir(upload_id)
        if chunk_dir.exists():
            shutil.rmtree(chunk_dir)

    @staticmethod
    def delete_file(path: str | None) -> None:
        if not path:
            return
        file_path = Path(path).resolve()
        root = LocalFileStorageService.upload_root()
        if root not in [file_path, *file_path.parents]:
            raise ValueError("拒绝删除上传目录之外的文件")
        if file_path.exists():
            file_path.unlink()

    @staticmethod
    def _safe_path(*parts: str) -> Path:
        root = LocalFileStorageService.upload_root()
        path = root.joinpath(*parts).resolve()
        if root not in [path, *path.parents]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="非法文件路径",
            )
        return path
