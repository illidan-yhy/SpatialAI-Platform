import argparse
import logging
import time

from app.db.session import SessionLocal
from app.services.task_runtime_maintenance_service import (
    TaskRuntimeMaintenanceService,
)


logger = logging.getLogger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="在计算节点清理保留期已过的失败任务运行目录",
    )
    parser.add_argument("--once", action="store_true", help="只扫描一轮")
    parser.add_argument(
        "--dry-run", action="store_true", help="只预览，不删除目录或更新数据库"
    )
    parser.add_argument(
        "--interval", type=float, default=300.0, help="扫描间隔，至少10秒"
    )
    parser.add_argument(
        "--limit", type=int, default=100, help="单轮最多检查的任务数"
    )
    args = parser.parse_args(argv)
    if args.interval < 10:
        parser.error("--interval 必须至少为10秒")
    if args.limit <= 0:
        parser.error("--limit 必须大于0")
    return args


def run_once(limit: int, dry_run: bool = False) -> int:
    with SessionLocal() as db:
        return TaskRuntimeMaintenanceService.run_once(
            db, limit=limit, dry_run=dry_run
        )


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    args = parse_args()
    while True:
        try:
            count = run_once(args.limit, args.dry_run)
            logger.info(
                "%s失败任务目录数量: %s",
                "预览" if args.dry_run else "已清理",
                count,
            )
        except Exception:
            logger.exception("失败任务目录维护扫描异常")
            if args.once:
                raise
        if args.once:
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
