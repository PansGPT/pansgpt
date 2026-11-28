import json
import uuid

from fastapi import Depends, HTTPException  # [TENANT FIX]

from app.core.database import get_db_connection  # [TENANT FIX]
from app.core.dependencies import UserContext, get_current_user  # [TENANT FIX]

FINALIZED_DOCUMENT = "(upload_expires_at IS NULL OR upload_etag IS NOT NULL)"


def document_scope_sql(university: str = "$1", viewer: str = "$2") -> str:
    """Build a shared document predicate from internal SQL parameter names."""
    return f"""
        university_id = {university} AND deleted_at IS NULL AND {FINALIZED_DOCUMENT} AND (
          (status = 'active' AND (
            ({viewer}::jsonb->>'staff')::boolean OR coalesce(cardinality(target_levels),0)=0
            OR {viewer}::jsonb->>'level' = ANY(target_levels::text[])
          ))
          OR ({viewer}::jsonb->>'reviewer')::boolean
          OR (({viewer}::jsonb->>'lecturer')::boolean AND uploaded_by=({viewer}::jsonb->>'id')::uuid)
        )
    """


DOCUMENT_SCOPE = document_scope_sql()


def document_viewer(user: UserContext, *, active_only: bool = False) -> str:
    roles = set(user.roles) | {user.role}
    reviewer = bool(roles & {"university_admin", "super_admin"})
    lecturer = "lecturer" in roles
    return json.dumps(
        {
            "id": str(user.id),
            "level": user.current_level,
            "staff": reviewer or lecturer,
            "reviewer": reviewer and not active_only,
            "lecturer": lecturer and not active_only,
        }
    )


def require_university(user: UserContext) -> uuid.UUID:  # [TENANT FIX]
    if user.university_id is None:  # [TENANT FIX]
        raise HTTPException(  # [TENANT FIX]
            status_code=403,  # [TENANT FIX]
            detail="A university is required to access this resource.",  # [TENANT FIX]
        )  # [TENANT FIX]
    return user.university_id  # [TENANT FIX]


async def check_document_scope(  # [TENANT FIX]
    document_id: str,  # [TENANT FIX]
    user: UserContext,  # [TENANT FIX]
    active_only: bool = False,  # [TENANT FIX]
) -> None:  # [TENANT FIX]
    university_id = require_university(user)  # [TENANT FIX]
    try:  # [TENANT FIX]
        doc_id = uuid.UUID(document_id)  # [TENANT FIX]
    except ValueError as exc:  # [TENANT FIX]
        raise HTTPException(status_code=404, detail="Document not found.") from exc  # [TENANT FIX]
    async with get_db_connection() as conn:  # [TENANT FIX]
        if conn is None:  # [TENANT FIX]
            raise HTTPException(  # [TENANT FIX]
                status_code=503,  # [TENANT FIX]
                detail="Unable to verify document access.",  # [TENANT FIX]
            )  # [TENANT FIX]
        row = await conn.fetchrow(  # [TENANT FIX]
            f"SELECT id FROM public.documents WHERE id = $1 AND {document_scope_sql('$2', '$3')}",
            doc_id,  # [TENANT FIX]
            university_id,  # [TENANT FIX]
            document_viewer(user, active_only=active_only),
        )  # [TENANT FIX]
    if row is None:  # [TENANT FIX]
        raise HTTPException(status_code=404, detail="Document not found.")  # [TENANT FIX]


async def require_scoped_document(  # [TENANT FIX]
    document_id: str,  # [TENANT FIX]
    current_user: UserContext = Depends(get_current_user),  # [TENANT FIX]
) -> str:  # [TENANT FIX]
    await check_document_scope(document_id, current_user)  # [TENANT FIX]
    return document_id  # [TENANT FIX]


async def require_owned_session(  # [TENANT FIX]
    session_id: str,  # [TENANT FIX]
    user: UserContext,  # [TENANT FIX]
    parent_message_id: str | None = None,  # [TENANT FIX]
) -> str | None:
    require_university(user)  # [TENANT FIX]
    try:  # [TENANT FIX]
        session_uuid = uuid.UUID(session_id)  # [TENANT FIX]
        parent_uuid = uuid.UUID(parent_message_id) if parent_message_id else None  # [TENANT FIX]
    except ValueError as exc:  # [TENANT FIX]
        raise HTTPException(  # [TENANT FIX]
            status_code=404,  # [TENANT FIX]
            detail="Conversation not found.",  # [TENANT FIX]
        ) from exc  # [TENANT FIX]
    parent = None  # [TENANT FIX]
    async with get_db_connection() as conn:  # [TENANT FIX]
        if conn is None:  # [TENANT FIX]
            raise HTTPException(  # [TENANT FIX]
                status_code=503,  # [TENANT FIX]
                detail="Unable to verify conversation access.",  # [TENANT FIX]
            )  # [TENANT FIX]
        session = await conn.fetchrow(  # [TENANT FIX]
            "SELECT id, document_id FROM public.chat_sessions "  # [TENANT FIX]
            "WHERE id = $1 AND user_id = $2 AND deleted_at IS NULL;",  # [TENANT FIX]
            session_uuid,  # [TENANT FIX]
            user.id,  # [TENANT FIX]
        )  # [TENANT FIX]
        if session is not None and parent_uuid is not None:  # [TENANT FIX]
            parent = await conn.fetchrow(  # [TENANT FIX]
                "SELECT id FROM public.chat_messages WHERE id = $1 AND session_id = $2;",  # [TENANT FIX]
                parent_uuid,  # [TENANT FIX]
                session_uuid,  # [TENANT FIX]
            )  # [TENANT FIX]
    if session is None:  # [TENANT FIX]
        raise HTTPException(status_code=404, detail="Conversation not found.")  # [TENANT FIX]
    if parent_uuid is not None and parent is None:  # [TENANT FIX]
        raise HTTPException(status_code=404, detail="Parent message not found.")  # [TENANT FIX]
    if session["document_id"] is not None:  # [TENANT FIX]
        await check_document_scope(  # [TENANT FIX]
            str(session["document_id"]),  # [TENANT FIX]
            user,  # [TENANT FIX]
            active_only=True,  # [TENANT FIX]
        )  # [TENANT FIX]
        return str(session["document_id"])
    return None
