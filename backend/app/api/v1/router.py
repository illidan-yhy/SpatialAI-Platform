from fastapi import APIRouter

from app.api.v1.admin_users import router as admin_users_router
from app.api.v1.admin_monitor import router as admin_monitor_router
from app.api.v1.auth import router as auth_router
from app.api.v1.result import router as result_router
from app.api.v1.result import task_result_router
from app.api.v1.metadata import router as metadata_router
from app.api.v1.task import router as task_router
from app.api.v1.upload import router as upload_router
from app.api.v1.user import router as user_router
from app.api.v1.wallet import router as wallet_router


api_router = APIRouter()

api_router.include_router(
    auth_router
)

api_router.include_router(
    user_router
)

api_router.include_router(
    admin_users_router
)

api_router.include_router(
    admin_monitor_router
)

api_router.include_router(
    wallet_router
)

api_router.include_router(
    upload_router
)

api_router.include_router(
    metadata_router
)

api_router.include_router(
    task_router
)

api_router.include_router(
    result_router
)

api_router.include_router(
    task_result_router
)
