from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services.wallet_service import WalletService
from app.utils.response import ResponseUtil


router = APIRouter(prefix="/wallet", tags=["Wallet"])


@router.get("")
async def get_wallet(
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user),
):
    wallet = WalletService.get_wallet(db, user)
    return ResponseUtil.success(
        data=wallet.model_dump(),
        message="获取钱包成功",
    )


@router.get("/transactions")
async def list_wallet_transactions(
        page: int = 1,
        page_size: int = 20,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user),
):
    data = WalletService.list_transactions(db, user, page, page_size)
    return ResponseUtil.success(
        data=data.model_dump(),
        message="获取积分流水成功",
    )
