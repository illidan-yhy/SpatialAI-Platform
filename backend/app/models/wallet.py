from datetime import datetime

from sqlalchemy import BigInteger
from sqlalchemy import Boolean
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy import text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.db.base import Base


class WalletTransactionType:
    RECHARGE = "recharge"
    BONUS = "bonus"
    RESERVE = "reserve"
    CONSUME = "consume"
    RELEASE = "release"
    REFUND = "refund"
    ADMIN_GRANT = "admin_grant"
    ADMIN_DEDUCT = "admin_deduct"
    EXPIRE = "expire"


class BillingStatus:
    RESERVED = "reserved"
    CHARGED = "charged"
    REFUNDED = "refunded"
    WAIVED = "waived"


class Wallet(Base):
    __tablename__ = "wallets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    wallet_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), unique=True, index=True
    )
    available_points: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    frozen_points: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    total_recharged_points: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    total_bonus_points: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    total_consumed_points: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class PricingRule(Base):
    __tablename__ = "pricing_rules"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    pricing_rule_id: Mapped[str] = mapped_column(
        String(80), unique=True, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    pipeline_name: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    points_required: Mapped[int] = mapped_column(BigInteger, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    effective_from: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    effective_to: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class RechargePackage(Base):
    __tablename__ = "recharge_packages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    package_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    amount_cents: Mapped[int] = mapped_column(BigInteger, nullable=False)
    base_points: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bonus_points: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, server_default=text("'CNY'")
    )
    display_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class PaymentOrder(Base):
    __tablename__ = "payment_orders"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    order_no: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"))
    wallet_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("wallets.id"))
    package_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("recharge_packages.id"), nullable=True
    )
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    amount_cents: Mapped[int] = mapped_column(BigInteger, nullable=False)
    base_points: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bonus_points: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="CNY")
    provider_transaction_id: Mapped[str | None] = mapped_column(
        String(128), unique=True
    )
    code_url: Mapped[str | None] = mapped_column(Text)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime)
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    transaction_id: Mapped[str] = mapped_column(
        String(80), unique=True, index=True
    )
    wallet_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("wallets.id"), index=True
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), index=True
    )
    transaction_type: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True
    )
    available_delta: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    frozen_delta: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("0")
    )
    available_after: Mapped[int] = mapped_column(BigInteger, nullable=False)
    frozen_after: Mapped[int] = mapped_column(BigInteger, nullable=False)
    upload_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("uploads.id"), nullable=True, index=True
    )
    task_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("tasks.id"), nullable=True, index=True
    )
    payment_order_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("payment_orders.id"), nullable=True, index=True
    )
    operator_user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=True
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(160), unique=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )


class AnalysisBilling(Base):
    __tablename__ = "analysis_billings"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    billing_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    upload_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("uploads.id"), unique=True, index=True
    )
    task_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("tasks.id"), unique=True, nullable=True
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), index=True
    )
    wallet_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("wallets.id"), index=True
    )
    pricing_rule_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("pricing_rules.id"), nullable=True
    )
    pricing_version: Mapped[int] = mapped_column(Integer, nullable=False)
    points_required: Mapped[int] = mapped_column(BigInteger, nullable=False)
    billing_status: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default=text("'reserved'"), index=True
    )
    reserve_transaction_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("wallet_transactions.id"), unique=True
    )
    consume_transaction_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("wallet_transactions.id"), unique=True
    )
    refund_transaction_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("wallet_transactions.id"), unique=True
    )
    refund_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    task_attached_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    settled_at: Mapped[datetime | None] = mapped_column(DateTime)
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
