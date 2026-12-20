from datetime import datetime
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from fastapi import HTTPException

from app.models.wallet import Wallet
from app.models.wallet import BillingStatus
from app.services.wallet_service import WalletService


class _FakeSession:
    def add(self, value: object) -> None:
        pass

    def flush(self) -> None:
        pass

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass

    def refresh(self, value: object) -> None:
        pass


def _wallet(points: int) -> Wallet:
    now = datetime.now()
    return Wallet(
        id=1,
        wallet_id="wal_test",
        user_id=2,
        available_points=points,
        frozen_points=0,
        total_recharged_points=points,
        total_bonus_points=0,
        total_consumed_points=0,
        version=0,
        created_at=now,
        updated_at=now,
    )


class WalletServiceTest(TestCase):
    def test_admin_upload_does_not_reserve_points(self) -> None:
        user = SimpleNamespace(id=1, is_admin=True)
        upload = SimpleNamespace(id=1, upload_id="upl_admin")

        result = WalletService.reserve_for_upload(
            _FakeSession(), user, upload
        )

        self.assertIsNone(result)

    def test_regular_upload_reserves_3000_points(self) -> None:
        db = _FakeSession()
        user = SimpleNamespace(id=2, is_admin=False)
        upload = SimpleNamespace(id=10, upload_id="upl_test")
        wallet = _wallet(5000)
        pricing = SimpleNamespace(id=1, points_required=3000, version=1)
        reserve_transaction = SimpleNamespace(id=20)
        billing = SimpleNamespace(id=30)

        with (
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_billing_by_upload_id",
                return_value=None,
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_active_pricing_rule",
                return_value=pricing,
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_by_user_id_for_update",
                return_value=wallet,
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.add_transaction",
                return_value=reserve_transaction,
            ),
            patch(
                "app.services.wallet_service.WalletRepository.add_billing",
                return_value=billing,
            ),
        ):
            result = WalletService.reserve_for_upload(db, user, upload)

        self.assertIs(result, billing)
        self.assertEqual(wallet.available_points, 2000)
        self.assertEqual(wallet.frozen_points, 3000)

    def test_regular_upload_rejects_insufficient_points(self) -> None:
        user = SimpleNamespace(id=2, is_admin=False)
        upload = SimpleNamespace(id=10, upload_id="upl_test")
        wallet = _wallet(2999)
        pricing = SimpleNamespace(id=1, points_required=3000, version=1)

        with (
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_billing_by_upload_id",
                return_value=None,
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_active_pricing_rule",
                return_value=pricing,
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_by_user_id_for_update",
                return_value=wallet,
            ),
        ):
            with self.assertRaises(HTTPException) as context:
                WalletService.reserve_for_upload(
                    _FakeSession(), user, upload
                )

        self.assertEqual(context.exception.status_code, 402)
        self.assertEqual(wallet.available_points, 2999)
        self.assertEqual(wallet.frozen_points, 0)

    def test_admin_cannot_deduct_more_than_available_points(self) -> None:
        target = SimpleNamespace(id=2, is_admin=False)
        admin = SimpleNamespace(id=1, is_admin=True)
        wallet = _wallet(100)

        with (
            patch(
                "app.services.wallet_service."
                "ConcurrencyRepository.lock_user_activity"
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_by_user_id_for_update",
                return_value=wallet,
            ),
        ):
            with self.assertRaises(HTTPException) as context:
                WalletService.adjust_points(
                    _FakeSession(), target, admin, -101, "测试扣减"
                )

        self.assertEqual(context.exception.status_code, 409)
        self.assertEqual(wallet.available_points, 100)

    def test_successful_task_consumes_frozen_points(self) -> None:
        wallet = _wallet(2000)
        wallet.frozen_points = 3000
        billing = SimpleNamespace(
            billing_status=BillingStatus.RESERVED,
            points_required=3000,
            upload_id=10,
        )
        task = SimpleNamespace(id=20, user_id=2, task_id="task_test")
        transaction = SimpleNamespace(id=40)

        with (
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_billing_by_task_id",
                return_value=billing,
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_by_user_id_for_update",
                return_value=wallet,
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.add_transaction",
                return_value=transaction,
            ),
        ):
            WalletService.consume_for_task(_FakeSession(), task)

        self.assertEqual(wallet.frozen_points, 0)
        self.assertEqual(wallet.total_consumed_points, 3000)
        self.assertEqual(billing.billing_status, BillingStatus.CHARGED)

    def test_failed_upload_refunds_frozen_points(self) -> None:
        wallet = _wallet(2000)
        wallet.frozen_points = 3000
        billing = SimpleNamespace(
            billing_status=BillingStatus.RESERVED,
            points_required=3000,
            task_id=None,
        )
        upload = SimpleNamespace(id=10, user_id=2, upload_id="upl_test")
        transaction = SimpleNamespace(id=50)

        with (
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_billing_by_upload_id",
                return_value=billing,
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.get_by_user_id_for_update",
                return_value=wallet,
            ),
            patch(
                "app.services.wallet_service."
                "WalletRepository.add_transaction",
                return_value=transaction,
            ),
        ):
            WalletService.refund_for_upload(
                _FakeSession(), upload, "上传失败"
            )

        self.assertEqual(wallet.available_points, 5000)
        self.assertEqual(wallet.frozen_points, 0)
        self.assertEqual(billing.billing_status, BillingStatus.REFUNDED)
