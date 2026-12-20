import argparse
import logging
import time

from app.db.session import SessionLocal
from app.services.wallet_maintenance_service import WalletMaintenanceService


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


def run_once(limit: int) -> int:
    with SessionLocal() as db:
        return WalletMaintenanceService.expire_upload_reservations(db, limit)


def main() -> None:
    parser = argparse.ArgumentParser(description="清理过期上传并退回冻结积分")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--interval", type=float, default=300.0)
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()

    while True:
        processed = run_once(args.limit)
        if processed:
            logger.info("已清理过期上传预约: %s", processed)
        if args.once:
            return
        time.sleep(max(args.interval, 10.0))


if __name__ == "__main__":
    main()
