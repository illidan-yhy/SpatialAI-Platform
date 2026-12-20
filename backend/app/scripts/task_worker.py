import argparse
import logging
import os
import socket

from app.core.config import settings
from app.services.task_worker_service import TaskWorkerService


logger = logging.getLogger(__name__)


def build_default_worker_id() -> str:
    return f"worker-{socket.gethostname()}-{os.getpid()}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="处理 queued AI 任务的本地 worker",
    )
    parser.add_argument(
        "--worker-id",
        default=build_default_worker_id(),
        help="worker 标识，默认使用 hostname + pid",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="只尝试处理一个任务后退出",
    )
    parser.add_argument(
        "--max-tasks",
        type=int,
        default=None,
        help="最多处理多少个任务后退出",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=None,
        help="无任务时轮询间隔秒数",
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    args = parse_args()
    logger.info("启动任务 worker: %s", args.worker_id)

    if args.once:
        result = TaskWorkerService.run_once(args.worker_id)
        logger.info(
            "单次处理结果: claimed=%s task_id=%s status=%s message=%s",
            result.claimed,
            result.task_id,
            result.status,
            result.message,
        )
        return

    try:
        TaskWorkerService.run_forever(
            worker_id=args.worker_id,
            poll_interval=args.poll_interval,
            max_tasks=args.max_tasks,
        )
    except KeyboardInterrupt:
        logger.info("收到退出信号，worker 已停止")


if __name__ == "__main__":
    main()
