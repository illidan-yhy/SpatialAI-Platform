from datetime import datetime
from datetime import timedelta
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from app.models.wallet import BillingStatus
from app.services.wallet_maintenance_service import WalletMaintenanceService


class _Session:
    def __init__(self) -> None:
        self.rollbacks = 0

    def rollback(self) -> None:
        self.rollbacks += 1


class WalletMaintenanceLockOrderTest(TestCase):
    def test_expiration_locks_upload_before_billing_and_deletion(self) -> None:
        events: list[str] = []
        upload = SimpleNamespace(id=7)
        billing = SimpleNamespace(
            upload_id=7,
            task_id=None,
            billing_status=BillingStatus.RESERVED,
            expires_at=datetime.now() - timedelta(hours=1),
        )

        def candidate(db):
            events.append("candidate")
            return billing if events.count("candidate") == 1 else None

        def lock_upload(db, upload_id, *, skip_locked=False):
            self.assertTrue(skip_locked)
            events.append("upload_lock")
            return upload

        def lock_billing(db, upload_id, *, for_update=False):
            self.assertTrue(for_update)
            events.append("billing_lock")
            return billing

        def delete(db, record):
            events.append("delete")

        with (
            patch(
                "app.services.wallet_maintenance_service."
                "WalletRepository.get_one_expired_unattached_billing",
                side_effect=candidate,
            ),
            patch(
                "app.services.wallet_maintenance_service."
                "UploadRepository.get_by_id_for_update",
                side_effect=lock_upload,
            ),
            patch(
                "app.services.wallet_maintenance_service."
                "WalletRepository.get_billing_by_upload_id",
                side_effect=lock_billing,
            ),
            patch(
                "app.services.wallet_maintenance_service."
                "UploadService.delete_upload_record",
                side_effect=delete,
            ),
        ):
            processed = WalletMaintenanceService.expire_upload_reservations(
                _Session(), limit=2
            )

        self.assertEqual(processed, 1)
        self.assertEqual(
            events,
            ["candidate", "upload_lock", "billing_lock", "delete", "candidate"],
        )
