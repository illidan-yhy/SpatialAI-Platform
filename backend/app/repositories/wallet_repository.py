from datetime import datetime

from sqlalchemy import or_
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.wallet import AnalysisBilling
from app.models.wallet import PricingRule
from app.models.wallet import Wallet
from app.models.wallet import WalletTransaction
from app.models.wallet import BillingStatus


class WalletRepository:

    @staticmethod
    def get_by_user_id(db: Session, user_id: int) -> Wallet | None:
        return db.scalar(select(Wallet).where(Wallet.user_id == user_id))

    @staticmethod
    def get_by_user_id_for_update(db: Session, user_id: int) -> Wallet | None:
        statement = (
            select(Wallet)
            .where(Wallet.user_id == user_id)
            .with_for_update()
        )
        return db.scalar(statement)

    @staticmethod
    def add_wallet(db: Session, wallet: Wallet) -> Wallet:
        db.add(wallet)
        db.flush()
        return wallet

    @staticmethod
    def add_transaction(
            db: Session,
            transaction: WalletTransaction,
    ) -> WalletTransaction:
        db.add(transaction)
        db.flush()
        return transaction

    @staticmethod
    def list_transactions(
            db: Session,
            user_id: int,
            page: int,
            page_size: int,
    ) -> list[WalletTransaction]:
        statement = (
            select(WalletTransaction)
            .where(WalletTransaction.user_id == user_id)
            .order_by(WalletTransaction.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(db.scalars(statement).all())

    @staticmethod
    def count_transactions(db: Session, user_id: int) -> int:
        from sqlalchemy import func

        statement = (
            select(func.count())
            .select_from(WalletTransaction)
            .where(WalletTransaction.user_id == user_id)
        )
        return db.scalar(statement) or 0

    @staticmethod
    def get_active_pricing_rule(
            db: Session,
            task_type: str,
            pipeline_name: str,
    ) -> PricingRule | None:
        now = datetime.now()
        statement = (
            select(PricingRule)
            .where(
                PricingRule.task_type == task_type,
                PricingRule.pipeline_name == pipeline_name,
                PricingRule.is_active.is_(True),
                PricingRule.effective_from <= now,
                or_(
                    PricingRule.effective_to.is_(None),
                    PricingRule.effective_to > now,
                ),
            )
            .order_by(PricingRule.version.desc())
            .limit(1)
        )
        return db.scalar(statement)

    @staticmethod
    def add_billing(db: Session, billing: AnalysisBilling) -> AnalysisBilling:
        db.add(billing)
        db.flush()
        return billing

    @staticmethod
    def get_billing_by_upload_id(
            db: Session,
            upload_id: int,
            for_update: bool = False,
    ) -> AnalysisBilling | None:
        statement = select(AnalysisBilling).where(
            AnalysisBilling.upload_id == upload_id
        )
        if for_update:
            statement = statement.with_for_update().execution_options(
                populate_existing=True
            )
        return db.scalar(statement)

    @staticmethod
    def get_billing_by_task_id(
            db: Session,
            task_id: int,
            for_update: bool = False,
    ) -> AnalysisBilling | None:
        statement = select(AnalysisBilling).where(
            AnalysisBilling.task_id == task_id
        )
        if for_update:
            statement = statement.with_for_update()
        return db.scalar(statement)

    @staticmethod
    def get_one_expired_unattached_billing(
            db: Session,
    ) -> AnalysisBilling | None:
        statement = (
            select(AnalysisBilling)
            .where(
                AnalysisBilling.billing_status == BillingStatus.RESERVED,
                AnalysisBilling.task_id.is_(None),
                AnalysisBilling.expires_at <= datetime.now(),
            )
            .order_by(AnalysisBilling.expires_at.asc())
            .limit(1)
        )
        return db.scalar(statement)
