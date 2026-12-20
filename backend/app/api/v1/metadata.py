from fastapi import APIRouter
from fastapi import Depends

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services.medical_metadata_service import MedicalMetadataService
from app.utils.response import ResponseUtil


router = APIRouter(prefix="/metadata", tags=["Medical Metadata"])


@router.get("/diseases")
async def list_diseases(
        user: User = Depends(get_current_user),
):
    return ResponseUtil.success(
        data=MedicalMetadataService.list_diseases(),
        message="获取肿瘤类型列表成功",
    )


@router.get("/panels")
async def list_panels(
        user: User = Depends(get_current_user),
):
    return ResponseUtil.success(
        data=MedicalMetadataService.list_panels(),
        message="获取Panel列表成功",
    )
