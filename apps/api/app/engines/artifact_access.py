"""Authorization and source checks for saved private file artifacts."""

import json
from uuid import UUID

from fastapi import HTTPException

from app.core.authorization import DOCUMENT_SCOPE, document_viewer
from app.core.database import get_db_connection
from app.core.dependencies import UserContext


def artifact_namespace(key: str, owner: UUID) -> UUID:
    parts = key.split("/")
    if (
        len(parts) != 5
        or parts[3] not in {"docs", "pdf", "pptx", "md"}
        or not parts[4]
        or ".." in key
        or any(
            c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-"
            for c in parts[4]
        )
    ):
        raise HTTPException(404, "File not found.")
    try:
        university = UUID(parts[1])
        if (parts[0] == "artifacts" and UUID(parts[2]) == owner) or (
            parts[0] == "universities" and parts[2] == "artifacts"
        ):
            return university
    except ValueError:
        pass
    raise HTTPException(404, "File not found.")


def json_value(value: object) -> object:
    return json.loads(value) if isinstance(value, str) else value


async def require_saved_artifact(key: str, user: UserContext) -> None:
    original_university = artifact_namespace(key, user.id)
    async with get_db_connection() as conn:
        if conn is None:
            raise HTTPException(503, "File access is temporarily unavailable.")
        rows = await conn.fetch(
            """SELECT s.document_id, s.deleted_at, m.citations, artifact
            FROM public.chat_messages m JOIN public.chat_sessions s ON s.id=m.session_id
            CROSS JOIN LATERAL jsonb_array_elements(CASE
                WHEN jsonb_typeof(m.tool_calls->'artifacts')='array'
                THEN m.tool_calls->'artifacts' ELSE '[]'::jsonb END) artifact
            WHERE s.user_id=$1 AND m.role='assistant'
              AND m.tool_calls ? 'artifacts'
              AND m.tool_calls->'artifacts' @> jsonb_build_array(jsonb_build_object('storage_key',$2::text))
              AND artifact->>'storage_key'=$2::text
              AND NOT EXISTS (
                SELECT 1 FROM public.chat_messages other
                JOIN public.chat_sessions other_session ON other_session.id=other.session_id
                WHERE other_session.user_id<>$1 AND other.tool_calls ? 'artifacts'
                  AND other.tool_calls->'artifacts'
                  @> jsonb_build_array(jsonb_build_object('storage_key',$2::text))
              )""",
            user.id,
            key,
        )
        if not any(row["deleted_at"] is None for row in rows):
            raise HTTPException(404, "File not found.")
        sources: set[UUID] = set()
        portable = True
        try:
            for row in rows:
                artifact = json_value(row["artifact"])
                citations = json_value(row["citations"]) or []
                if not isinstance(artifact, dict) or not isinstance(citations, list):
                    raise ValueError("Unrecognized artifact metadata")
                portable &= artifact.get("personal_sources_verified") is True
                if row["document_id"] is not None:
                    sources.add(row["document_id"])
                source_ids = artifact.get("source_document_ids", [])
                if not isinstance(source_ids, list):
                    raise ValueError("Unrecognized source metadata")
                sources.update(UUID(source) for source in source_ids)
                sources.update(UUID(c["document_id"]) for c in citations if c.get("document_id"))
        except (ValueError, TypeError, AttributeError) as exc:
            raise HTTPException(404, "File not found.") from exc
        if (sources or not portable) and user.university_id != original_university:
            raise HTTPException(404, "File not found.")
        if sources:
            allowed = await conn.fetchval(
                f"SELECT count(*) FROM public.documents WHERE {DOCUMENT_SCOPE} AND id=ANY($3::uuid[])",
                user.university_id,
                document_viewer(user, active_only=True),
                list(sources),
            )
            if allowed != len(sources):
                raise HTTPException(404, "File not found.")
