"""Copy one explicitly reviewed manifest row without overwriting or deleting either object."""

import argparse
import asyncio
import hashlib
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from botocore.exceptions import ClientError

from app.engines.storage_keys import artifact_university, is_canonical

_BUCKETS = {
    "pansgpt-library-staging": "pansgpt-staging",
    "pansgpt-library-production": "pansgpt-production",
}
_MAX_BYTES = 50 * 1024 * 1024


@dataclass(frozen=True)
class Move:
    source_bucket: str
    source_key: str
    destination_bucket: str
    destination_key: str
    byte_size: int


@dataclass(frozen=True)
class Verification:
    sha256: str
    source_etag: str
    destination_etag: str


async def _read_version(
    client: Any, bucket: str, key: str, expected_size: int
) -> tuple[bytes, str, str]:
    where = {"Bucket": bucket, "Key": key}
    metadata = await client.head_object(**where)
    etag = metadata.get("ETag")
    if metadata.get("ContentLength") != expected_size or not etag:
        raise ValueError("Storage version does not match the reviewed byte size.")
    stream = (await client.get_object(**where, IfMatch=etag))["Body"]
    data = bytearray()
    async with stream:
        while part := await stream.read(min(1024 * 1024, expected_size - len(data) + 1)):
            data.extend(part)
            if len(data) > expected_size:
                raise ValueError("Storage stream exceeded the reviewed byte size.")
    if len(data) != expected_size:
        raise ValueError("Storage stream was incomplete.")
    return bytes(data), str(etag), metadata.get("ContentType", "application/octet-stream")


async def copy_verified(source: Any, destination: Any, move: Move) -> Verification:
    """Conditionally create a copy, then read and hash both exact versions."""
    if (
        _BUCKETS.get(move.source_bucket) != move.destination_bucket
        or is_canonical(move.source_key)
        or not is_canonical(move.destination_key)
        or not 0 < move.byte_size <= _MAX_BYTES
    ):
        raise ValueError("Invalid reviewed storage move.")
    contents, source_etag, content_type = await _read_version(
        source, move.source_bucket, move.source_key, move.byte_size
    )
    digest = hashlib.sha256(contents).hexdigest()
    try:
        await destination.put_object(
            Bucket=move.destination_bucket,
            Key=move.destination_key,
            ContentType=content_type,
            ContentLength=move.byte_size,
            Body=contents,
            IfNoneMatch="*",
        )
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") not in {"412", "PreconditionFailed"}:
            raise
    del contents
    copied, destination_etag, _ = await _read_version(
        destination, move.destination_bucket, move.destination_key, move.byte_size
    )
    if hashlib.sha256(copied).hexdigest() != digest:
        raise ValueError("Destination contents differ; resolve the collision without overwriting.")
    return Verification(digest, source_etag, destination_etag)


async def run_staging_command(action: str) -> int:
    """Use only the staging pair and the previously approved manifest."""
    from app.core.config import settings
    from app.core.database import require_db_connection
    from app.engines.storage import storage_engine

    ref = "nrzbjhqtcxlfiyvoeanb"
    dsn = urlsplit(settings.DATABASE_URL or "")
    host = dsn.hostname or ""
    if (
        settings.ENVIRONMENT != "staging"
        or settings.r2_bucket_name != "pansgpt-library-staging"
        or settings.r2_canonical_bucket != "pansgpt-staging"
        or settings.SUPABASE_URL != f"https://{ref}.supabase.co"
        or not (
            host == f"db.{ref}.supabase.co"
            or host.endswith(".pooler.supabase.com")
            and unquote(dsn.username or "").endswith(f".{ref}")
        )
        or dsn.port != 5432
        or parse_qs(dsn.query).get("sslmode") != ["verify-full"]
        or not parse_qs(dsn.query).get("sslrootcert")
        or not (urlsplit(settings.r2_endpoint_url or "").hostname or "").endswith(
            ".r2.cloudflarestorage.com"
        )
    ):
        raise ValueError("Staging migration targets differ from the approved resources.")

    async with require_db_connection() as conn:
        if await conn.fetchval(
            "SELECT count(*) FROM public.r2_storage_moves WHERE source_bucket<>'pansgpt-library-staging'"
        ):
            raise ValueError("The manifest contains rows outside the staged bucket pair.")
        if action in {"rebind", "rollback"}:
            if action == "rebind" and await conn.fetchval(
                "SELECT count(*) FROM public.r2_storage_moves WHERE state='planned'"
            ):
                raise ValueError("Some manifest rows are unverified.")
            return await conn.fetchval(
                "SELECT public.rebind_r2_storage_moves($1)", action == "rollback"
            )
        rows = await conn.fetch(
            """SELECT m.*,
              CASE m.kind
                WHEN 'original' THEN EXISTS(SELECT 1 FROM public.documents d
                  WHERE d.id=m.record_id AND d.university_id=m.university_id
                    AND d.storage_key=m.source_key AND d.file_size_bytes=m.byte_size)
                WHEN 'converted' THEN EXISTS(SELECT 1 FROM public.documents d
                  WHERE d.id=m.record_id AND d.university_id=m.university_id
                    AND d.converted_key=m.source_key)
                WHEN 'attachment' THEN EXISTS(SELECT 1 FROM public.chat_attachments a
                  WHERE a.id=m.record_id AND a.user_id=m.owner_id AND a.session_id=m.session_id
                    AND a.object_key=m.source_key AND a.byte_size=m.byte_size)
                ELSE (
                  SELECT count(*)>0 AND bool_and(s.user_id=m.owner_id AND c.role='assistant')
                  FROM public.chat_messages c JOIN public.chat_sessions s ON s.id=c.session_id
                  WHERE c.tool_calls->'artifacts' @> jsonb_build_array(jsonb_build_object('storage_key',m.source_key))
                )
              END AS referenced,
              EXISTS(SELECT 1 FROM public.storage_cleanup_jobs WHERE object_key IN (m.source_key,m.destination_key)) AS cleanup
              FROM public.r2_storage_moves m WHERE state IN ('planned','verified') ORDER BY source_key"""
        )
    if any(
        not row["referenced"]
        or row["cleanup"]
        or (
            row["kind"] == "artifact"
            and artifact_university(row["source_key"], row["owner_id"]) != row["university_id"]
        )
        for row in rows
    ):
        raise ValueError("A copy candidate lacks a saved reference or is pending cleanup.")
    async with (
        storage_engine.get_client() as source,
        storage_engine.get_client(canonical=True) as destination,
    ):
        for row in rows:
            move = Move(
                row["source_bucket"],
                row["source_key"],
                row["destination_bucket"],
                row["destination_key"],
                row["byte_size"],
            )
            result = await copy_verified(source, destination, move)
            async with require_db_connection() as conn:
                changed = await conn.execute(
                    """UPDATE public.r2_storage_moves SET state='verified',sha256=$3,
                      source_etag=$4,destination_etag=$5,verified_at=now()
                      WHERE source_key=$1 AND destination_key=$2 AND state IN ('planned','verified')""",
                    move.source_key,
                    move.destination_key,
                    result.sha256,
                    result.source_etag,
                    result.destination_etag,
                )
                if changed != "UPDATE 1":
                    raise RuntimeError("The reviewed manifest changed during copying.")
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["copy", "rebind", "rollback"])
    parser.add_argument("--confirm-staging-window", action="store_true", required=True)
    args = parser.parse_args()
    try:
        count = asyncio.run(run_staging_command(args.action))
    except Exception as exc:
        raise SystemExit(
            f"Storage migration stopped ({type(exc).__name__}). Check private evidence."
        ) from None
    print(f"Staging storage migration {args.action} processed {count} reviewed manifest rows.")


if __name__ == "__main__":
    main()
