"""Durable compensation for a write interrupted before its owner record commits."""

from app.core.database import require_db_connection


async def schedule_uncommitted_object_cleanup(key: str) -> None:
    async with require_db_connection(timeout=3) as conn:
        await conn.execute(
            """INSERT INTO public.storage_cleanup_jobs(object_key, next_attempt_at)
            VALUES($1, now()+interval '1 hour') ON CONFLICT(object_key) DO NOTHING""",
            key,
        )
