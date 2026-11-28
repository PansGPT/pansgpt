"""Retry external object deletion after the database's daily retention transaction."""

import asyncio
from typing import Any

import structlog

from app.core.database import close_db_pool, get_db_connection, init_db_pool, start_db_recovery
from app.engines.job_outbox import reconcile_jobs
from app.engines.storage import storage_engine

logger = structlog.get_logger(__name__)


async def startup(ctx: dict[str, Any]) -> None:
    if await init_db_pool(max_size=3) is None:
        start_db_recovery(max_size=3)
    await reconcile_jobs(ctx)


async def shutdown(ctx: dict[str, Any]) -> None:
    from app.engines.provider_capacity import close_capacity

    await close_capacity()
    await close_db_pool()


async def cleanup_storage(ctx: dict[str, Any]) -> None:
    # The lease avoids duplicate work and expires after a crashed consumer. Exact
    # keys come from committed deletion triggers or pre-upload compensation.
    async with get_db_connection() as conn:
        if conn is None:
            return
        rows = await conn.fetch(
            """WITH due AS (
                SELECT id FROM public.storage_cleanup_jobs
                WHERE NOT is_prefix AND attempts<10 AND next_attempt_at<=now()
                ORDER BY next_attempt_at,id LIMIT 20 FOR UPDATE SKIP LOCKED
            )
            UPDATE public.storage_cleanup_jobs j SET next_attempt_at=now()+interval '5 minutes'
            FROM due WHERE j.id=due.id RETURNING j.*"""
        )
    for row in rows:
        job = (row["id"], row["next_attempt_at"])
        try:
            async with get_db_connection() as conn:
                if conn is None:
                    continue
                referenced = await conn.fetchval(
                    """SELECT public.storage_object_referenced($1) OR EXISTS(
                      SELECT 1 FROM public.r2_storage_moves WHERE source_key=$1 AND state='applied')""",
                    row["object_key"],
                )
                if referenced:
                    await conn.execute(
                        """DELETE FROM public.storage_cleanup_jobs
                        WHERE id=$1 AND next_attempt_at=$2
                          AND (public.storage_object_referenced(object_key) OR EXISTS(
                            SELECT 1 FROM public.r2_storage_moves WHERE source_key=object_key AND state='applied'))""",
                        *job,
                    )
                    continue
            async with asyncio.timeout(12):
                if not await storage_engine.delete_object(row["object_key"]):
                    raise RuntimeError("Storage object deletion failed")
            async with get_db_connection() as conn:
                if conn is not None:
                    await conn.execute(
                        "DELETE FROM public.storage_cleanup_jobs WHERE id=$1 AND next_attempt_at=$2",
                        *job,
                    )
        except Exception as exc:
            logger.warning(
                "storage_cleanup_retry", job_id=str(row["id"]), error_type=type(exc).__name__
            )
            delay = min(3600, 30 * 2 ** row["attempts"])
            async with get_db_connection() as conn:
                if conn is not None:
                    await conn.execute(
                        """UPDATE public.storage_cleanup_jobs SET attempts=attempts+1,
                        next_attempt_at=now()+$3::integer*interval '1 second'
                        WHERE id=$1 AND next_attempt_at=$2""",
                        *job,
                        delay,
                    )
