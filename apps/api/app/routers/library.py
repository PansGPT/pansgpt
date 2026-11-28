# ==============================================================================
# PansGPT 2.0 Library & Ingestion API Router (Roadmap Phase 5: 5.2)
# Multi-endpoint, Dual-Mounting Alias, Complete CRUD & Segment Inspection
# ==============================================================================

import json
import logging
import uuid
from urllib.parse import quote

import asyncpg
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.core.authorization import (
    DOCUMENT_SCOPE,
    FINALIZED_DOCUMENT,
    document_scope_sql,
    document_viewer,
    require_scoped_document,
    require_university,
)
from app.core.config import settings
from app.core.database import DatabaseUnavailable, get_db_connection, require_db_connection
from app.core.dependencies import (  # [TENANT FIX]
    UserContext,  # [TENANT FIX]
    get_current_user,  # [TENANT FIX]
    require_admin_or_super_admin,  # [TENANT FIX]
    require_lecturer,  # [PRELAUNCH FIX]
)  # [TENANT FIX]
from app.core.ids import uuid7  # [LEFTOVER FIX]
from app.engines.arq_producer import dispatch_ingestion_job, enqueue_ingestion_job
from app.engines.artifact_access import require_saved_artifact
from app.engines.job_outbox import record_job
from app.engines.presentations import presentation_preview
from app.engines.storage import storage_engine
from app.engines.storage_keys import document_key
from app.engines.thumbnail import document_thumbnail
from app.models.library import (
    ConfirmUploadResponse,
    DocumentDetailResponse,
    DocumentPatchRequest,
    DocumentSegmentResponse,
    DocumentUploadRequest,
    DocumentUploadResponse,
    PdfUrlResponse,
)
from app.models.presentation import PresentationPreviewResponse
from app.routers.library_catalog import router as catalog_router
from app.routers.reader import router as reader_router

router = APIRouter(prefix="/library", tags=["Library & Ingestion"])
router.include_router(catalog_router)
router.include_router(reader_router)
logger = logging.getLogger(__name__)


@router.get("/{document_id}/thumbnail", response_class=Response)
async def get_document_thumbnail(
    document_id: str,
    auth_user: UserContext = Depends(get_current_user),
    _document_scope: str = Depends(require_scoped_document),
) -> Response:
    """Private first-page preview from the same authorized PDF used by the reader."""
    async with get_db_connection() as conn:
        if conn is None:
            raise HTTPException(status_code=503, detail="Preview is unavailable.")
        row = await conn.fetchrow(
            "SELECT storage_key, converted_key FROM public.documents "
            f"WHERE {DOCUMENT_SCOPE} AND id=$3",
            require_university(auth_user),
            document_viewer(auth_user),
            uuid.UUID(document_id),
        )
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    key = row["converted_key"] or row["storage_key"]
    if not key or not key.lower().endswith(".pdf"):
        raise HTTPException(status_code=404, detail="PDF preview is not ready.")
    try:
        image = await document_thumbnail(key)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Document preview is unavailable.") from exc
    except Exception as exc:
        logger.warning(
            "document_thumbnail_failed document_id=%s error_type=%s",
            document_id,
            type(exc).__name__,
        )
        raise HTTPException(status_code=503, detail="Document preview is unavailable.") from exc
    return Response(
        image,
        media_type="image/png",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


# ------------------------------------------------------------------------------
# 1. Initialize Document Upload (Stage 1)
# ------------------------------------------------------------------------------
@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Initialize document upload & receive presigned R2 PUT URL",
)
async def initialize_document_upload(
    payload: DocumentUploadRequest,
    auth_user: UserContext = Depends(require_lecturer),  # [PRELAUNCH FIX]
    target_university_id: uuid.UUID | None = Query(default=None, alias="university_id"),
) -> DocumentUploadResponse:  # [PRELAUNCH FIX]
    """
    Stage 1: Generates an immutable Cloudflare R2 path and a time-limited presigned PUT URL.
    The client streams the PDF directly to R2 edge storage ($0 egress).
    """
    if not isinstance(target_university_id, uuid.UUID):
        target_university_id = None
    if target_university_id is not None and (
        "super_admin" not in auth_user.roles or not settings.ENABLE_GOVERNANCE
    ):
        target_university_id = None  # Ordinary staff cannot override their authenticated tenant.
    university_id = str(target_university_id or require_university(auth_user))
    doc_id = str(uuid7())  # [LEFTOVER FIX]
    try:  # [PRELAUNCH FIX]
        ext = payload.upload_extension()  # [PRELAUNCH FIX]
    except ValueError as exc:  # [PRELAUNCH FIX]
        raise HTTPException(status_code=400, detail=str(exc)) from exc  # [PRELAUNCH FIX]
    if payload.file_size_bytes <= 0:
        raise HTTPException(422, "Choose a nonempty document.")
    if payload.file_size_bytes > settings.MAX_UPLOAD_MB * 1024 * 1024:  # [PRELAUNCH FIX]
        raise HTTPException(  # [PRELAUNCH FIX]
            status_code=413,  # [PRELAUNCH FIX]
            detail=f"File exceeds the {settings.MAX_UPLOAD_MB} MB upload limit.",  # [PRELAUNCH FIX]
        )  # [PRELAUNCH FIX]

    storage_key = document_key(university_id, doc_id, ext)

    if not settings.DATABASE_URL:  # [PRELAUNCH FIX]
        raise HTTPException(  # [PRELAUNCH FIX]
            status_code=503,  # [PRELAUNCH FIX]
            detail="Unable to create upload record.",  # [PRELAUNCH FIX]
        )  # [PRELAUNCH FIX]
    document_status = (  # [PRELAUNCH FIX]
        "active"  # [PRELAUNCH FIX]
        if (set(auth_user.roles) | {auth_user.role})  # [PRELAUNCH FIX]
        & {"university_admin", "super_admin"}  # [PRELAUNCH FIX]
        else "pending_review"  # [PRELAUNCH FIX]
    )  # [PRELAUNCH FIX]
    try:  # [PRELAUNCH FIX]
        async with require_db_connection(timeout=3) as conn, conn.transaction():
            if settings.ENABLE_GOVERNANCE:
                allocation = await conn.fetchrow(
                    "SELECT max_storage_bytes,status FROM public.universities WHERE id=$1 FOR UPDATE",
                    uuid.UUID(university_id),
                )
                if allocation is None or allocation["status"] != "active":
                    raise HTTPException(423, "This university is not accepting uploads.")
                used = await conn.fetchval(
                    "SELECT coalesce(sum(file_size_bytes),0) FROM public.documents WHERE university_id=$1 AND deleted_at IS NULL",
                    uuid.UUID(university_id),
                )
                if used + payload.file_size_bytes > allocation["max_storage_bytes"]:
                    raise HTTPException(
                        413, "This upload exceeds the university storage allocation."
                    )
            # A link failure rolls the inserted document back before returning an error. [PRELAUNCH FIX]
            inserted = await conn.execute(  # [PRELAUNCH FIX]
                "INSERT INTO public.documents ("  # [PRELAUNCH FIX]
                "id, university_id, title, course_code, course_title, topic, lecturer_name, "  # [PRELAUNCH FIX]
                "storage_key, file_size_bytes, mime_type, target_levels, academic_session, "  # [PRELAUNCH FIX]
                "semester, status, embedding_status, uploaded_by, upload_expires_at) VALUES ("  # [PRELAUNCH FIX]
                "$1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, 'pending', $15, now()+interval '15 minutes');",  # [PRELAUNCH FIX]
                uuid.UUID(doc_id),  # [PRELAUNCH FIX]
                uuid.UUID(university_id),  # [PRELAUNCH FIX]
                payload.title,  # [PRELAUNCH FIX]
                payload.course_code.upper().strip(),  # [PRELAUNCH FIX]
                payload.course_title.strip(),  # [PRELAUNCH FIX]
                payload.topic,  # [PRELAUNCH FIX]
                payload.lecturer_name,  # [PRELAUNCH FIX]
                storage_key,  # [PRELAUNCH FIX]
                payload.file_size_bytes,  # [PRELAUNCH FIX]
                payload.mime_type,  # [PRELAUNCH FIX]
                payload.target_levels,  # [PRELAUNCH FIX]
                payload.academic_session,  # [PRELAUNCH FIX]
                payload.semester,  # [PRELAUNCH FIX]
                document_status,  # [PRELAUNCH FIX]
                auth_user.id,
            )  # [PRELAUNCH FIX]
            if inserted != "INSERT 0 1":  # [PRELAUNCH FIX]
                raise HTTPException(  # [PRELAUNCH FIX]
                    status_code=503,  # [PRELAUNCH FIX]
                    detail="Unable to create upload record.",  # [PRELAUNCH FIX]
                )  # [PRELAUNCH FIX]
            try:  # [PRELAUNCH FIX]
                if not storage_engine.is_configured:  # [PRELAUNCH FIX]
                    raise OSError("Upload storage is not configured.")  # [PRELAUNCH FIX]
                presigned_url = await storage_engine.generate_presigned_put_url(  # [PRELAUNCH FIX]
                    key=storage_key,  # [PRELAUNCH FIX]
                    content_type=payload.mime_type,  # [PRELAUNCH FIX]
                    expires_in=900,
                    content_length=payload.file_size_bytes,
                )  # [PRELAUNCH FIX]
                if not presigned_url:  # [PRELAUNCH FIX]
                    raise OSError("Upload storage returned no link.")  # [PRELAUNCH FIX]
            except Exception as exc:  # [PRELAUNCH FIX]
                if not settings.local_dev_enabled:  # [PRELAUNCH FIX]
                    raise HTTPException(  # [PRELAUNCH FIX]
                        status_code=503,  # [PRELAUNCH FIX]
                        detail="Upload storage is unavailable.",  # [PRELAUNCH FIX]
                    ) from exc  # [PRELAUNCH FIX]
                presigned_url = f"https://mock-r2.pansgpt.com/{storage_key}?signature=mock_dev_token"  # [PRELAUNCH FIX]
    except HTTPException:  # [PRELAUNCH FIX]
        raise  # [PRELAUNCH FIX]
    except Exception as exc:  # [PRELAUNCH FIX]
        raise HTTPException(  # [PRELAUNCH FIX]
            status_code=503,  # [PRELAUNCH FIX]
            detail="Unable to create upload record.",  # [PRELAUNCH FIX]
        ) from exc  # [PRELAUNCH FIX]

    return DocumentUploadResponse(
        document_id=doc_id,
        storage_key=storage_key,
        presigned_upload_url=presigned_url,
        expires_in_seconds=900,
    )


# ------------------------------------------------------------------------------
# 2. Confirm Upload & Enqueue Ingestion (Stage 1 Completion)
# ------------------------------------------------------------------------------
@router.post(
    "/{document_id}/confirm-upload",
    response_model=ConfirmUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Confirm client upload completion and dispatch background ingestion worker",
)
@router.post(
    "/documents/{document_id}/complete",
    response_model=ConfirmUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Alias: Confirm client upload completion and dispatch worker",
)
async def confirm_document_upload(
    document_id: str,
    auth_user: UserContext = Depends(require_lecturer),  # [PRELAUNCH FIX]
) -> ConfirmUploadResponse:
    """Finalize an owned immutable upload and commit its outbox entry exactly once."""
    try:
        document_uuid = uuid.UUID(document_id)
    except ValueError as exc:
        raise HTTPException(404, "Upload not found.") from exc
    roles = set(auth_user.roles) | {auth_user.role}
    university = (
        None
        if "super_admin" in roles and settings.ENABLE_GOVERNANCE
        else require_university(auth_user)
    )
    scope = (document_uuid, university, auth_user.id)
    select = """
        SELECT id, storage_key, file_size_bytes, mime_type, status, upload_etag,
               upload_expires_at, upload_expires_at > now() AS current_upload
        FROM public.documents WHERE id=$1 AND university_id=coalesce($2, university_id) AND uploaded_by=$3
          AND deleted_at IS NULL
    """
    try:
        async with require_db_connection(timeout=3) as conn:
            row = await conn.fetchrow(select, *scope)
        if row is None:
            raise HTTPException(404, "Upload not found.")
        if row["status"] not in {"active", "pending_review"}:
            raise HTTPException(409, "This upload can no longer be confirmed.")
        etag = row["upload_etag"]
        if etag is None:
            if not row["current_upload"]:
                raise HTTPException(409, "This upload reservation expired. Start a new upload.")
            try:
                etag = await storage_engine.verify_document_upload(
                    row["storage_key"], row["file_size_bytes"], row["mime_type"]
                )
            except ValueError as exc:
                raise HTTPException(
                    422, "The uploaded file does not match its size or type."
                ) from exc
            if etag is None:
                raise HTTPException(
                    409, "The uploaded file has not arrived yet. Retry confirmation."
                )

        new_job = None
        async with require_db_connection(timeout=3) as conn, conn.transaction():
            current = await conn.fetchrow(select + " FOR UPDATE", *scope)
            if current is None:
                raise HTTPException(404, "Upload not found.")
            if current["status"] not in {"active", "pending_review"} or any(
                current[field] != row[field]
                for field in ("storage_key", "file_size_bytes", "mime_type")
            ):
                raise HTTPException(409, "The upload changed. Retry from the document list.")
            if current["upload_etag"] is None:
                if not current["current_upload"]:
                    raise HTTPException(409, "This upload reservation expired. Start a new upload.")
                await conn.execute(
                    "UPDATE public.documents SET upload_etag=$2, updated_at=now() WHERE id=$1",
                    scope[0],
                    etag,
                )
                if current["status"] == "active":
                    new_job = await record_job(
                        document_id, current["storage_key"], "ingest_document_job", connection=conn
                    )
            elif current["upload_etag"] != etag:
                raise HTTPException(409, "The uploaded file changed.")
            if current["status"] == "pending_review":
                return ConfirmUploadResponse(
                    document_id=document_id,
                    mode="awaiting_approval",
                    message="Upload verified. Processing will start after approval.",
                )
            job_id = new_job or await conn.fetchval(
                "SELECT id FROM public.background_jobs WHERE document_id=$1 AND job_name='ingest_document_job'",
                scope[0],
            )
        if new_job:
            await dispatch_ingestion_job(document_id, row["storage_key"], new_job)
        return ConfirmUploadResponse(
            document_id=document_id,
            job_id=str(job_id) if job_id else None,
            mode="queued",
            message="Document upload verified. Background processing is scheduled.",
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(503, "Unable to confirm the upload. Retry confirmation.") from exc


# ------------------------------------------------------------------------------
# 2B. Direct Byte Streaming Artifact & Document Download
# Must be defined BEFORE /documents/{document_id} to prevent path collision
# ------------------------------------------------------------------------------
@router.get(
    "/artifacts/download",
    summary="Download an owned generated artifact as an attachment",  # [CHAT FIX]
)
async def download_document_or_artifact(
    key: str = Query(..., description="Cloudflare R2 storage key"),
    filename: str | None = Query(
        default=None, description="Override download filename (without extension)"
    ),
    auth_user: UserContext = Depends(get_current_user),  # [CHAT FIX]
) -> Response:
    key = await require_saved_artifact(key, auth_user)
    return await _download_storage_file(key, filename)


@router.get("/artifacts/presentation", response_model=PresentationPreviewResponse)
async def preview_presentation(
    response: Response,
    key: str = Query(min_length=1, max_length=500),
    auth_user: UserContext = Depends(get_current_user),
) -> PresentationPreviewResponse:
    if not key.endswith(".pptx"):
        raise HTTPException(404, "Presentation not found.")
    key = await require_saved_artifact(key, auth_user)
    try:
        preview = await presentation_preview(key)
    except ClientError as exc:
        if str(exc.response.get("Error", {}).get("Code")) in {"NoSuchKey", "NotFound", "404"}:
            raise HTTPException(404, "Presentation not found.") from exc
        raise HTTPException(503, "Presentation storage is unavailable.") from exc
    except ValueError as exc:
        raise HTTPException(
            422, "This presentation cannot be previewed. Download it to view the file."
        ) from exc
    except Exception as exc:
        raise HTTPException(
            503, "Presentation preview is temporarily unavailable. Please retry."
        ) from exc
    response.headers["Cache-Control"] = "private, no-store"
    return preview


async def _download_storage_file(key: str, filename: str | None) -> Response:  # [CHAT FIX]
    """Serve bytes after the calling route has checked authorization. [CHAT FIX]"""
    ext = key.rsplit(".", 1)[-1].lower() if "." in key else "bin"
    media_types = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "md": "text/markdown",
        "json": "application/json",
    }

    # Build a clean, human-readable filename
    if filename:
        safe_name = "".join(c if c.isalnum() or c in "-_ " else "_" for c in filename).strip()
        safe_name = safe_name.replace(" ", "_")
        clean_filename = f"{safe_name}.{ext}"
    else:
        clean_filename = key.split("/")[-1]

    try:
        data = await storage_engine.download_bytes(key)
    except ClientError as exc:
        if str(exc.response.get("Error", {}).get("Code")) in {"NoSuchKey", "NotFound", "404"}:
            raise HTTPException(status_code=404, detail="File not found.") from exc
        raise HTTPException(
            status_code=503, detail="File storage is temporarily unavailable."
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail="File storage is temporarily unavailable."
        ) from exc
    ascii_filename = clean_filename.encode("ascii", "ignore").decode() or f"PansGPT.{ext}"
    return Response(
        content=data,
        media_type=media_types.get(ext, "application/octet-stream"),
        headers={
            "Content-Disposition": (
                f'attachment; filename="{ascii_filename}"; '
                f"filename*=UTF-8''{quote(clean_filename, safe='')}"
            ),
            "Content-Length": str(len(data)),
            "Cache-Control": "private, no-store",
        },
    )


@router.get(  # [TENANT FIX 2]
    "/documents/download",  # [TENANT FIX 2]
    summary="Download a library document after verifying access",  # [TENANT FIX 2]
)  # [TENANT FIX 2]
async def download_library_document(  # [TENANT FIX 2]
    key: str = Query(..., description="Cloudflare R2 document storage key"),  # [TENANT FIX 2]
    filename: str | None = Query(None, description="Override download filename"),  # [TENANT FIX 2]
    current_user: UserContext = Depends(get_current_user),  # [TENANT FIX 2]
) -> Response:  # [TENANT FIX 2]
    if not key or ".." in key or key.startswith("/"):  # [TENANT FIX 2]
        raise HTTPException(status_code=404, detail="File not found.")  # [TENANT FIX 2]
    roles = set(current_user.roles) | {current_user.role}
    is_super_admin = "super_admin" in roles
    university = None if is_super_admin else current_user.university_id
    if university is None and not is_super_admin:
        raise HTTPException(404, "File not found.")
    async with get_db_connection() as conn:
        if conn is None:
            raise HTTPException(503, "Document access is temporarily unavailable.")
        found = await conn.fetchval(
            "WITH requested AS (SELECT coalesce((SELECT destination_key FROM public.r2_storage_moves "
            "WHERE source_key=$3 AND state='applied'),$3) AS key) "
            f"SELECT requested.key FROM public.documents CROSS JOIN requested WHERE {document_scope_sql('coalesce($1, university_id)')} "
            "AND (storage_key=requested.key OR converted_key=requested.key)",
            university,
            document_viewer(current_user),
            key,
        )
    if found is None:
        raise HTTPException(404, "File not found.")
    return await _download_storage_file(found, filename)


# ------------------------------------------------------------------------------
# 3. Single Document Metadata (GET /library/documents/{id})
# ------------------------------------------------------------------------------
@router.get(
    "/documents/{document_id}",
    response_model=DocumentDetailResponse,
    summary="Get detailed metadata for a single document",
)
async def get_single_document(
    document_id: str,
    auth_user: UserContext = Depends(get_current_user),  # [TENANT FIX]
    _document_scope: str = Depends(require_scoped_document),  # [TENANT FIX]
) -> DocumentDetailResponse:
    """Fetch metadata and embedding status for a specific document."""
    try:
        doc_uuid = uuid.UUID(document_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found.",
        )

    if not settings.DATABASE_URL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is not configured.",
        )

    try:
        async with require_db_connection(timeout=3) as conn:
            row = await conn.fetchrow(
                """
                SELECT id, university_id, title, course_code, course_title,
                       topic, lecturer_name, storage_key, page_count, file_size_bytes,
                       mime_type, status, embedding_status, embedding_progress,
                       total_chunks, target_levels, academic_session, semester,
                       created_at::text,
                       (SELECT COALESCE(jsonb_object_agg(status,n),'{}'::jsonb)
                        FROM (SELECT status,count(*)::int AS n FROM public.document_images WHERE document_id=$1 GROUP BY status) image_totals) AS image_counts
                FROM public.documents
                WHERE id = $1 AND deleted_at IS NULL;
                """,
                doc_uuid,
            )

            segments_rows = await conn.fetch(
                """
                SELECT id, document_id, title, title_source, start_page, end_page, order_index
                FROM public.document_segments
                WHERE document_id = $1
                ORDER BY order_index ASC;
                """,
                uuid.UUID(document_id),
            )

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document '{document_id}' not found.",
            )

        segments = [
            DocumentSegmentResponse(
                id=str(s["id"]),
                document_id=str(s["document_id"]),
                title=s["title"],
                title_source=s["title_source"],
                start_page=s["start_page"],
                end_page=s["end_page"],
                order_index=s["order_index"],
            )
            for s in segments_rows
        ]
        counts = row.get("image_counts")
        if isinstance(counts, str):
            counts = json.loads(counts)
        completeness = "unknown"
        if counts is not None:
            if row["embedding_status"] == "failed":
                completeness = "failed"
            elif row["embedding_status"] != "completed":
                completeness = "pending"
            elif any(counts.get(key, 0) for key in ("pending", "failed", "skipped")):
                completeness = "partial"
            else:
                completeness = "complete"

        return DocumentDetailResponse(
            id=str(row["id"]),
            university_id=str(row["university_id"]),
            title=row["title"],
            course_code=row["course_code"],
            course_title=row["course_title"],
            topic=row["topic"],
            lecturer_name=row["lecturer_name"],
            storage_key=row["storage_key"],
            page_count=row["page_count"],
            file_size_bytes=row["file_size_bytes"],
            mime_type=row["mime_type"],
            status=row["status"],
            embedding_status=row["embedding_status"],
            embedding_progress=row["embedding_progress"],
            total_chunks=row["total_chunks"],
            target_levels=row["target_levels"] or [],
            academic_session=row["academic_session"],
            semester=row["semester"],
            created_at=row["created_at"],
            segments=segments,
            image_counts=counts,
            ingestion_completeness=completeness,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database query error: {e!s}",
        )


# ------------------------------------------------------------------------------
# 4. Partial Metadata Update (PATCH /library/documents/{id})
# ------------------------------------------------------------------------------
@router.patch(
    "/documents/{document_id}",
    response_model=DocumentDetailResponse,
    summary="Update document title, course code, lecturer, or status (Admin only)",
)
async def update_document_metadata(
    document_id: str,
    payload: DocumentPatchRequest,
    auth_user: UserContext = Depends(require_admin_or_super_admin),  # [TENANT FIX]
) -> dict[str, str]:
    """Allows university admins to partially update document metadata."""
    if not settings.DATABASE_URL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is not configured.",
        )

    roles = set(auth_user.roles) | {auth_user.role}  # [CHAT FIX 2]
    university_id = (  # [CHAT FIX 2]
        None if "super_admin" in roles else require_university(auth_user)  # [CHAT FIX 2]
    )  # [CHAT FIX 2]
    updates = []
    values = [university_id]  # [CHAT FIX 2]
    idx = 3  # [CHAT FIX 2]

    for field, val in payload.model_dump(exclude_unset=True).items():
        if val is not None:
            updates.append(f"{field} = ${idx}")
            values.append(val)
            idx += 1

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="No valid fields provided for update.",
        )

    if payload.status == "active":  # [CHAT FIX 2]
        updates.append(f"reviewed_by = ${idx}")  # [CHAT FIX 2]
        values.append(auth_user.id)  # [CHAT FIX 2]
        updates.append("reviewed_at = now()")  # [CHAT FIX 2]
    updates.append("updated_at = now()")
    query = f"""
        UPDATE public.documents
        SET {", ".join(updates)}
        WHERE id = $1 AND deleted_at IS NULL AND {FINALIZED_DOCUMENT}
          AND ($2::uuid IS NULL OR university_id = $2)
        RETURNING id, storage_key, embedding_status, upload_etag; -- [CHAT FIX 2]
    """

    new_job = None
    try:
        async with require_db_connection(timeout=3) as conn, conn.transaction():
            res = await conn.fetchrow(query, uuid.UUID(document_id), *values)
            if not res:
                raise HTTPException(404, "Document not found.")
            if (
                payload.status == "active"
                and res["embedding_status"] == "pending"
                and res.get("upload_etag")
            ):
                new_job = await record_job(
                    document_id, res["storage_key"], "ingest_document_job", connection=conn
                )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(503, "Document update is temporarily unavailable.") from exc

    if new_job:
        await dispatch_ingestion_job(document_id, res["storage_key"], new_job)
    elif payload.status == "active" and res.get("embedding_status") == "pending":
        # Existing documents predating upload verification keep the legacy storage check.
        try:  # [CHAT FIX 2] A missing upload may wait; a storage outage must be reported.
            stored_size = await storage_engine.get_object_size(res["storage_key"])
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail="Document approved, but upload storage could not be checked. Please retry approval.",
            ) from exc
        if stored_size is not None:
            job_id = await enqueue_ingestion_job(document_id, res["storage_key"])
            if not job_id:
                raise HTTPException(
                    status_code=503,
                    detail="Document approved, but processing could not be queued. Please retry approval.",
                )
    return await get_single_document(document_id, auth_user=auth_user)  # [TENANT FIX]


# ------------------------------------------------------------------------------
# 5. Soft-Delete Document (DELETE /library/documents/{id})
# ------------------------------------------------------------------------------
@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft-delete document by setting deleted_at (Admin only)",
)
async def soft_delete_document(
    document_id: str,
    auth_user: UserContext = Depends(require_admin_or_super_admin),  # [TENANT FIX]
    _document_scope: str = Depends(require_scoped_document),  # [TENANT FIX]
) -> None:
    """Marks document as deleted (deleted_at = now()). Chunks remain for audit until hard purged."""
    if not settings.DATABASE_URL:
        return None

    try:
        async with require_db_connection(timeout=3) as conn:
            await conn.execute(
                """
                UPDATE public.documents
                SET deleted_at = now(), updated_at = now()
                WHERE id = $1 AND deleted_at IS NULL;
                """,
                uuid.UUID(document_id),
            )
        return None
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database deletion error: {e!s}",
        )


# ------------------------------------------------------------------------------
# 6. List Document Topic Segments (GET /library/documents/{id}/segments)
# ------------------------------------------------------------------------------
@router.get(
    "/documents/{document_id}/segments",
    response_model=list[DocumentSegmentResponse],
    summary="Get hierarchical topic segments for a document",
)
async def get_document_segments(
    document_id: str,
    auth_user: UserContext = Depends(get_current_user),  # [TENANT FIX]
    _document_scope: str = Depends(require_scoped_document),  # [TENANT FIX]
) -> list[DocumentSegmentResponse]:
    """Returns the ordered hierarchical chapter and topic segments of a document."""
    if not settings.DATABASE_URL:
        return []

    try:
        async with require_db_connection(timeout=3) as conn:
            rows = await conn.fetch(
                """
                SELECT id, document_id, title, title_source, start_page, end_page, order_index
                FROM public.document_segments
                WHERE document_id = $1
                ORDER BY order_index ASC;
                """,
                uuid.UUID(document_id),
            )

        return [
            DocumentSegmentResponse(
                id=str(r["id"]),
                document_id=str(r["document_id"]),
                title=r["title"],
                title_source=r["title_source"],
                start_page=r["start_page"],
                end_page=r["end_page"],
                order_index=r["order_index"],
            )
            for r in rows
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database query error: {e!s}",
        )


# ------------------------------------------------------------------------------
# 7. Get 15-Minute Presigned Streaming URL (GET /library/{id}/pdf-url)
# ------------------------------------------------------------------------------
@router.get(
    "/{document_id}/pdf-url",
    response_model=PdfUrlResponse,
    summary="Get 15-minute presigned GET streaming URL for PDF reader",
)
async def get_document_pdf_stream_url(
    document_id: str,
    response: Response,
    auth_user: UserContext = Depends(get_current_user),  # [TENANT FIX]
    _document_scope: str = Depends(require_scoped_document),  # [TENANT FIX]
) -> PdfUrlResponse:
    from app.routers.library_catalog import catalog_pdf

    return await catalog_pdf(uuid.UUID(document_id), response, auth_user)


# ------------------------------------------------------------------------------
# 8. List Accessible Documents (GET /library/documents)
# ------------------------------------------------------------------------------
@router.get(
    "/documents",
    response_model=list[DocumentDetailResponse],
    summary="List course documents scoped to university and level",
)
async def list_documents(
    course_code: str | None = Query(None, description="Optional course code filter (e.g. PCL 401)"),
    auth_user: UserContext = Depends(get_current_user),  # [TENANT FIX]
) -> list[DocumentDetailResponse]:
    target_uni = require_university(auth_user)  # [TENANT FIX]
    results: list[DocumentDetailResponse] = []
    if settings.DATABASE_URL:
        try:
            query = f"""
                SELECT id, university_id, title, course_code, course_title,
                       topic, lecturer_name, storage_key, page_count, file_size_bytes,
                       mime_type, status, embedding_status, embedding_progress,
                       total_chunks, target_levels, academic_session, semester,
                       created_at::text
                FROM public.documents WHERE {DOCUMENT_SCOPE}
            """
            params = [target_uni, document_viewer(auth_user)]
            if course_code:
                query += " AND course_code = $3"
                params.append(course_code.upper().strip())
            query += " ORDER BY created_at DESC LIMIT 50;"

            async with require_db_connection(timeout=3) as conn:
                rows = await conn.fetch(query, *params)

            for r in rows:
                results.append(
                    DocumentDetailResponse(
                        id=str(r["id"]),
                        university_id=str(r["university_id"]),
                        title=r["title"],
                        course_code=r["course_code"],
                        course_title=r["course_title"],
                        topic=r["topic"],
                        lecturer_name=r["lecturer_name"],
                        storage_key=r["storage_key"],
                        page_count=r["page_count"],
                        file_size_bytes=r["file_size_bytes"],
                        mime_type=r["mime_type"],
                        status=r["status"],
                        embedding_status=r["embedding_status"],
                        embedding_progress=r["embedding_progress"],
                        total_chunks=r["total_chunks"],
                        target_levels=r["target_levels"] or [],
                        academic_session=r["academic_session"],
                        semester=r["semester"],
                        created_at=r["created_at"],
                    )
                )
        except (DatabaseUnavailable, asyncpg.PostgresConnectionError, OSError, TimeoutError) as exc:
            if not settings.local_dev_enabled:
                raise HTTPException(503, "Document storage is unavailable.") from exc

    return results


# ------------------------------------------------------------------------------
# 9. Trigger Re-embedding (POST /library/{id}/reembed)
# ------------------------------------------------------------------------------
@router.post(
    "/{document_id}/reembed",
    summary="Queue replacement ingestion while preserving the searchable index",
)
async def reembed_document(
    document_id: str,
    auth_user: UserContext = Depends(require_admin_or_super_admin),  # [TENANT FIX]
    _document_scope: str = Depends(require_scoped_document),  # [TENANT FIX]
) -> dict[str, str]:
    if settings.DATABASE_URL:
        try:
            async with require_db_connection(timeout=3) as conn:
                await conn.execute(
                    "SELECT public.prepare_document_reembed($1);",
                    uuid.UUID(document_id),
                )
            return {"status": "ok", "message": "Document re-embedding queued"}
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to queue re-embedding: {e!s}",
            )
    raise HTTPException(status_code=503, detail="Job storage is unavailable.")


# ------------------------------------------------------------------------------
# 10. Documents Alias Router (Resolves Endpoint Path Discrepancy - Roadmap 5.2)
# ------------------------------------------------------------------------------
documents_router = APIRouter(prefix="/documents", tags=["Documents"])
documents_router.add_api_route(
    "/{document_id}/thumbnail", get_document_thumbnail, methods=["GET"], response_class=Response
)
documents_router.add_api_route(
    "/upload",
    initialize_document_upload,
    methods=["POST"],
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
documents_router.add_api_route(
    "/{document_id}/confirm-upload",
    confirm_document_upload,
    methods=["POST"],
    response_model=ConfirmUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
documents_router.add_api_route(
    "/{document_id}/complete",
    confirm_document_upload,
    methods=["POST"],
    response_model=ConfirmUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
documents_router.add_api_route(
    "/{document_id}", get_single_document, methods=["GET"], response_model=DocumentDetailResponse
)
documents_router.add_api_route(
    "/{document_id}",
    update_document_metadata,
    methods=["PATCH"],
    response_model=DocumentDetailResponse,
)
documents_router.add_api_route(
    "/{document_id}",
    soft_delete_document,
    methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT,
)
documents_router.add_api_route(
    "/{document_id}/segments",
    get_document_segments,
    methods=["GET"],
    response_model=list[DocumentSegmentResponse],
)
documents_router.add_api_route(
    "/{document_id}/pdf-url",
    get_document_pdf_stream_url,
    methods=["GET"],
    response_model=PdfUrlResponse,
)
documents_router.add_api_route("/{document_id}/reembed", reembed_document, methods=["POST"])
documents_router.add_api_route(
    "", list_documents, methods=["GET"], response_model=list[DocumentDetailResponse]
)
