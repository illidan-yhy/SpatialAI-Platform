from sqlalchemy.orm import Session
from datetime import datetime

from app.models.wallet import BillingStatus
from app.repositories.upload_repository import UploadRepository
from app.repositories.wallet_repository import WalletRepository
from app.services.upload_service import UploadService


class WalletMaintenanceService:

    @staticmethod
    def expire_upload_reservations(db: Session, limit: int = 100) -> int:
        processed = 0
        while processed < max(limit, 1):
            candidate = WalletRepository.get_one_expired_unattached_billing(db)
            if candidate is None:
                break
            upload = UploadRepository.get_by_id_for_update(
                db, candidate.upload_id, skip_locked=True
            )
            if upload is None:
                db.rollback()
                break
            billing = WalletRepository.get_billing_by_upload_id(
                db, upload.id, for_update=True
            )
            if (
                    billing is None
                    or billing.billing_status != BillingStatus.RESERVED
                    or billing.task_id is not None
                    or billing.expires_at > datetime.now()
            ):
                db.rollback()
                continue
            UploadService.delete_upload_record(db, upload)
            processed += 1
        return processed
