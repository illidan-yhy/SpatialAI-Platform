from datetime import datetime
from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException
from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.task import Task
from app.models.upload import Upload
from app.models.user import User
from app.models.wallet import AnalysisBilling
from app.models.wallet import BillingStatus
from app.models.wallet import Wallet
from app.models.wallet import WalletTransaction
from app.models.wallet import WalletTransactionType
from app.repositories.concurrency_repository import ConcurrencyRepository
from app.repositories.wallet_repository import WalletRepository
from app.repositories.upload_repository import UploadRepository
from app.schemas.wallet import WalletResponse
from app.schemas.wallet import WalletTransactionListData
from app.schemas.wallet import WalletTransactionResponse


class WalletService:

    @staticmethod
    def create_wallet(db: Session, user_id: int) -> Wallet:
        wallet = Wallet(
            wallet_id=f"wal_{uuid4().hex}",
            user_id=user_id,
            available_points=0,
            frozen_points=0,
            total_recharged_points=0,
            total_bonus_points=0,
            total_consumed_points=0,
            version=0,
        )
        return WalletRepository.add_wallet(db, wallet)

    @staticmethod
    def get_or_create_wallet(db: Session, user_id: int) -> Wallet:
        wallet = WalletRepository.get_by_user_id(db, user_id)
        if wallet is not None:
            return wallet
        ConcurrencyRepository.lock_user_activity(db, user_id)
        wallet = WalletRepository.get_by_user_id(db, user_id)
        if wallet is None:
            wallet = WalletService.create_wallet(db, user_id)
        return wallet

    @staticmethod
    def get_wallet(db: Session, user: User) -> WalletResponse:
        wallet = WalletService.get_or_create_wallet(db, user.id)
        db.commit()
        db.refresh(wallet)
        return WalletService.to_response(wallet)

    @staticmethod
    def list_transactions(
            db: Session,
            user: User,
            page: int,
            page_size: int,
    ) -> WalletTransactionListData:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        items = WalletRepository.list_transactions(
            db, user.id, page, page_size
        )
        total = WalletRepository.count_transactions(db, user.id)
        return WalletTransactionListData(
            items=[WalletService.transaction_to_response(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    def adjust_points(
            db: Session,
            target_user: User,
            current_admin: User,
            points: int,
            reason: str,
    ) -> WalletResponse:
        if target_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="管理员用户不使用积分，不能调整管理员积分",
            )
        ConcurrencyRepository.lock_user_activity(db, target_user.id)
        wallet = WalletRepository.get_by_user_id_for_update(db, target_user.id)
        if wallet is None:
            wallet = WalletService.create_wallet(db, target_user.id)
        if points < 0 and wallet.available_points < abs(points):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="用户可用积分不足，不能完成扣减",
            )

        wallet.available_points += points
        wallet.version += 1
        wallet.updated_at = datetime.now()
        transaction_type = (
            WalletTransactionType.ADMIN_GRANT
            if points > 0 else WalletTransactionType.ADMIN_DEDUCT
        )
        WalletRepository.add_transaction(
            db,
            WalletTransaction(
                transaction_id=f"wtx_{uuid4().hex}",
                wallet_id=wallet.id,
                user_id=target_user.id,
                transaction_type=transaction_type,
                available_delta=points,
                frozen_delta=0,
                available_after=wallet.available_points,
                frozen_after=wallet.frozen_points,
                operator_user_id=current_admin.id,
                idempotency_key=f"admin:{current_admin.id}:{uuid4().hex}",
                description=reason,
            ),
        )
        db.add(wallet)
        db.commit()
        db.refresh(wallet)
        return WalletService.to_response(wallet)

    @staticmethod
    def reserve_for_upload(
            db: Session,
            user: User,
            upload: Upload,
    ) -> AnalysisBilling | None:
        if user.is_admin:
            return None
        existing = WalletRepository.get_billing_by_upload_id(
            db, upload.id, for_update=True
        )
        if existing is not None:
            return existing

        pricing = WalletRepository.get_active_pricing_rule(
            db,
            "spatial_omics_pipeline",
            settings.pipeline_default_name,
        )
        if pricing is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="空间组学任务价格尚未配置",
            )
        wallet = WalletRepository.get_by_user_id_for_update(db, user.id)
        if wallet is None:
            wallet = WalletService.create_wallet(db, user.id)
        required = pricing.points_required
        if wallet.available_points < required:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "message": "积分不足，不能开始上传",
                    "required_points": required,
                    "available_points": wallet.available_points,
                    "shortfall": required - wallet.available_points,
                },
            )

        wallet.available_points -= required
        wallet.frozen_points += required
        wallet.version += 1
        wallet.updated_at = datetime.now()
        db.add(wallet)
        reserve_tx = WalletRepository.add_transaction(
            db,
            WalletTransaction(
                transaction_id=f"wtx_{uuid4().hex}",
                wallet_id=wallet.id,
                user_id=user.id,
                transaction_type=WalletTransactionType.RESERVE,
                available_delta=-required,
                frozen_delta=required,
                available_after=wallet.available_points,
                frozen_after=wallet.frozen_points,
                upload_id=upload.id,
                idempotency_key=f"upload:{upload.upload_id}:reserve",
                description="创建上传会话，冻结空间组学分析积分",
            ),
        )
        return WalletRepository.add_billing(
            db,
            AnalysisBilling(
                billing_id=f"bill_{uuid4().hex}",
                upload_id=upload.id,
                user_id=user.id,
                wallet_id=wallet.id,
                pricing_rule_id=pricing.id,
                pricing_version=pricing.version,
                points_required=required,
                billing_status=BillingStatus.RESERVED,
                reserve_transaction_id=reserve_tx.id,
                expires_at=datetime.now() + timedelta(
                    hours=settings.wallet_upload_reservation_hours
                ),
            ),
        )

    @staticmethod
    def attach_task(
            db: Session,
            user: User,
            upload: Upload,
            task: Task,
    ) -> None:
        if user.is_admin:
            return
        billing = WalletRepository.get_billing_by_upload_id(
            db, upload.id, for_update=True
        )
        if billing is None:
            billing = WalletService.reserve_for_upload(db, user, upload)
        if billing is None or billing.billing_status != BillingStatus.RESERVED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="当前上传没有可用的积分冻结记录",
            )
        if billing.task_id is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="当前上传已经创建过分析任务",
            )
        if billing.expires_at < datetime.now():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="上传的积分冻结已过期，请重新上传",
            )
        billing.task_id = task.id
        billing.task_attached_at = datetime.now()
        billing.updated_at = datetime.now()
        db.add(billing)

    @staticmethod
    def extend_reservation_after_upload(db: Session, upload: Upload) -> None:
        billing = WalletRepository.get_billing_by_upload_id(
            db, upload.id, for_update=True
        )
        if billing is None or billing.billing_status != BillingStatus.RESERVED:
            return
        billing.expires_at = datetime.now() + timedelta(
            hours=settings.wallet_upload_reservation_hours
        )
        billing.updated_at = datetime.now()
        db.add(billing)

    @staticmethod
    def consume_for_task(db: Session, task: Task) -> None:
        billing = WalletRepository.get_billing_by_task_id(
            db, task.id, for_update=True
        )
        if billing is None or billing.billing_status != BillingStatus.RESERVED:
            return
        wallet = WalletRepository.get_by_user_id_for_update(db, task.user_id)
        if wallet is None or wallet.frozen_points < billing.points_required:
            raise RuntimeError("冻结积分异常，无法结算任务")
        required = billing.points_required
        wallet.frozen_points -= required
        wallet.total_consumed_points += required
        wallet.version += 1
        wallet.updated_at = datetime.now()
        db.add(wallet)
        tx = WalletRepository.add_transaction(
            db,
            WalletTransaction(
                transaction_id=f"wtx_{uuid4().hex}",
                wallet_id=wallet.id,
                user_id=task.user_id,
                transaction_type=WalletTransactionType.CONSUME,
                available_delta=0,
                frozen_delta=-required,
                available_after=wallet.available_points,
                frozen_after=wallet.frozen_points,
                upload_id=billing.upload_id,
                task_id=task.id,
                idempotency_key=f"task:{task.task_id}:consume",
                description="空间组学任务成功，结算冻结积分",
            ),
        )
        billing.billing_status = BillingStatus.CHARGED
        billing.consume_transaction_id = tx.id
        billing.settled_at = datetime.now()
        billing.updated_at = datetime.now()
        db.add(billing)

    @staticmethod
    def refund_for_upload(
            db: Session,
            upload: Upload,
            reason: str,
            task: Task | None = None,
    ) -> None:
        billing = WalletRepository.get_billing_by_upload_id(
            db, upload.id, for_update=True
        )
        if billing is None or billing.billing_status != BillingStatus.RESERVED:
            return
        wallet = WalletRepository.get_by_user_id_for_update(db, upload.user_id)
        if wallet is None or wallet.frozen_points < billing.points_required:
            raise RuntimeError("冻结积分异常，无法退回积分")
        required = billing.points_required
        wallet.available_points += required
        wallet.frozen_points -= required
        wallet.version += 1
        wallet.updated_at = datetime.now()
        db.add(wallet)
        task_id = task.id if task else billing.task_id
        task_public_id = task.task_id if task else None
        tx = WalletRepository.add_transaction(
            db,
            WalletTransaction(
                transaction_id=f"wtx_{uuid4().hex}",
                wallet_id=wallet.id,
                user_id=upload.user_id,
                transaction_type=WalletTransactionType.REFUND,
                available_delta=required,
                frozen_delta=-required,
                available_after=wallet.available_points,
                frozen_after=wallet.frozen_points,
                upload_id=upload.id,
                task_id=task_id,
                idempotency_key=(
                    f"task:{task_public_id}:refund"
                    if task_public_id else f"upload:{upload.upload_id}:refund"
                ),
                description=reason,
            ),
        )
        billing.billing_status = BillingStatus.REFUNDED
        billing.refund_transaction_id = tx.id
        billing.refund_reason = reason
        billing.refunded_at = datetime.now()
        billing.updated_at = datetime.now()
        db.add(billing)

    @staticmethod
    def refund_for_task(db: Session, task: Task, reason: str) -> None:
        upload = UploadRepository.get_by_id(db, task.upload_id)
        if upload is None:
            raise RuntimeError("任务关联的上传记录不存在，无法退回积分")
        WalletService.refund_for_upload(db, upload, reason, task)

    @staticmethod
    def to_response(wallet: Wallet) -> WalletResponse:
        return WalletResponse(
            wallet_id=wallet.wallet_id,
            user_id=wallet.user_id,
            available_points=wallet.available_points,
            frozen_points=wallet.frozen_points,
            total_recharged_points=wallet.total_recharged_points,
            total_bonus_points=wallet.total_bonus_points,
            total_consumed_points=wallet.total_consumed_points,
            created_at=wallet.created_at,
            updated_at=wallet.updated_at,
        )

    @staticmethod
    def transaction_to_response(
            transaction: WalletTransaction,
    ) -> WalletTransactionResponse:
        return WalletTransactionResponse(
            transaction_id=transaction.transaction_id,
            transaction_type=transaction.transaction_type,
            available_delta=transaction.available_delta,
            frozen_delta=transaction.frozen_delta,
            available_after=transaction.available_after,
            frozen_after=transaction.frozen_after,
            description=transaction.description,
            created_at=transaction.created_at,
        )
