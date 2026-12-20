from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session


class ConcurrencyRepository:
    """PostgreSQL transaction locks for per-user creation limits."""

    @staticmethod
    def lock_user_activity(db: Session, user_id: int) -> None:
        # The lock is released automatically when the current transaction
        # commits or rolls back. Upload and task creation share one key so
        # concurrent requests from the same user are serialized.
        db.execute(select(func.pg_advisory_xact_lock(user_id)))
