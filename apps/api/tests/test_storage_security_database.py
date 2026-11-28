"""Exercise the versioned storage contracts on a disposable PostgreSQL instance."""

import asyncio
import json
import os
from unittest.mock import AsyncMock
from urllib.parse import urlsplit
from uuid import uuid4

import asyncpg
import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis

from app.core import authorization, dependencies
from app.core.config import settings
from app.core.dependencies import UserContext
from app.engines import artifact_access, job_outbox, storage_retention
from app.engines.reader_snips import require_attachment_source
from app.engines.storage_keys import artifact_key, attachment_key, document_key
from app.main import app
from app.routers import library
from workers import maintenance

pytestmark = [pytest.mark.live, pytest.mark.asyncio]


@pytest.fixture
async def database():
    url = os.environ.get("GOVERNANCE_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires the disposable governance and storage PostgreSQL schema")
    target = urlsplit(url)
    if target.hostname != "127.0.0.1" or target.path != "/pansgpt_governance_test":
        pytest.fail("Storage tests require a designated loopback database")
    async with asyncpg.create_pool(url, min_size=1, max_size=4) as pool:
        assert await pool.fetchval(
            "SELECT to_regprocedure('public.storage_object_referenced(text)') IS NOT NULL"
        )
        yield pool


async def university(db):
    uid = uuid4()
    await db.execute(
        "INSERT INTO public.universities(id,name,slug) VALUES($1,$2,$2)", uid, str(uid)
    )
    return uid


async def account(db, campus, role, level="400"):
    uid = uuid4()
    email = f"{uid}@test.invalid"
    await db.execute("INSERT INTO auth.users VALUES($1)", uid)
    await db.execute(
        "INSERT INTO public.users(id,university_id,email,first_name,roles,current_level) "
        "VALUES($1,$2,$3,'Synthetic',ARRAY[$4::user_role],$5)",
        uid,
        campus,
        email,
        role,
        level,
    )
    return UserContext(uid, email, role, [role], campus, current_level=level)


async def document(db, campus, author, status="active"):
    uid = uuid4()
    await db.execute(
        "INSERT INTO public.documents(id,university_id,uploaded_by,title,course_code,course_title,"
        "storage_key,file_size_bytes,mime_type,target_levels,status) "
        "VALUES($1,$2,$3,'Synthetic','PCL 401','Study',$4,32,'application/pdf',ARRAY['400']::university_level[],$5)",
        uid,
        campus,
        author.id,
        f"synthetic/{uid}.pdf",
        status,
    )
    return uid


def r2_key(campus, owner):
    return f"artifacts/{campus}/{owner.id}/pdf/{uuid4()}.pdf"


async def chat(db, owner, key, source=None, *, portable=False):
    session = uuid4()
    await db.execute(
        "INSERT INTO public.chat_sessions(id,user_id,document_id) VALUES($1,$2,$3)",
        session,
        owner.id,
        source,
    )
    await db.execute(
        "INSERT INTO public.chat_messages(session_id,role,content,tool_calls) "
        "VALUES($1,'assistant','Synthetic',$2::jsonb)",
        session,
        json.dumps({"artifacts": [{"storage_key": key, "personal_sources_verified": portable}]}),
    )
    return session


async def test_document_scope_preserves_reviewer_rights_and_blocks_peer_level_and_tenant(
    database, monkeypatch
):
    monkeypatch.setattr(authorization, "get_db_connection", database.acquire)
    campus = await university(database)
    lecturer = await account(database, campus, "lecturer")
    peer = await account(database, campus, "lecturer")
    reviewer = await account(database, campus, "university_admin")
    student = await account(database, campus, "student")
    wrong_level = await account(database, campus, "student", "300")
    foreign = await account(database, await university(database), "student")
    draft = str(await document(database, campus, lecturer, "pending_review"))
    published = str(await document(database, campus, lecturer))
    for user in (lecturer, reviewer):
        await authorization.check_document_scope(draft, user)
    await authorization.check_document_scope(published, student, active_only=True)
    for doc, user in (
        (draft, student),
        (draft, peer),
        (published, wrong_level),
        (published, foreign),
    ):
        with pytest.raises(HTTPException) as denied:
            await authorization.check_document_scope(doc, user)
        assert denied.value.status_code == 404

    await database.execute(
        "UPDATE public.users SET account_status='suspended' WHERE id=$1", student.id
    )
    async with database.acquire() as conn, conn.transaction():
        await conn.execute("SET LOCAL ROLE authenticated")
        assert not await conn.fetchval(
            "SELECT has_table_privilege(current_user,'public.documents','UPDATE')"
        )
        for user, expected in ((wrong_level, 0), (student, 0), (peer, 1), (reviewer, 2)):
            await conn.fetchval("SELECT set_config('request.jwt.claim.sub',$1,true)", str(user.id))
            assert (
                await conn.fetchval(
                    "SELECT count(*) FROM public.documents WHERE university_id=$1", campus
                )
                == expected
            )


async def test_anonymous_and_suspended_requests_stop_before_signed_links_or_storage(
    database, monkeypatch
):
    campus = await university(database)
    user = await account(database, campus, "student")
    uid = await document(database, campus, user)
    await database.execute(
        "UPDATE public.users SET account_status='suspended' WHERE id=$1", user.id
    )
    monkeypatch.setattr(dependencies, "get_db_connection", database.acquire)
    monkeypatch.setattr(dependencies, "_verify_token", lambda _: {"sub": str(user.id)})
    monkeypatch.setattr(settings, "LOCAL_DEV_MODE", False)
    monkeypatch.setattr(settings, "ENABLE_GOVERNANCE", False)
    read, sign = AsyncMock(), AsyncMock()
    monkeypatch.setattr(library.storage_engine, "download_bytes", read)
    monkeypatch.setattr(library.storage_engine, "generate_presigned_get_url", sign)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for path in (
            f"/library/documents/download?key=synthetic/{uid}.pdf",
            f"/library/{uid}/pdf-url",
            f"/library/catalog/{uid}/pdf",
            f"/library/{uid}/thumbnail",
            f"/library/artifacts/download?key={r2_key(campus, user)}",
        ):
            assert (await client.get("/api/v1" + path)).status_code == 401
            response = await client.get(
                "/api/v1" + path, headers={"Authorization": "Bearer fixture"}
            )
            assert response.status_code == 403
    read.assert_not_awaited()
    sign.assert_not_awaited()


async def test_artifact_lifecycle_and_revoked_reader_source(database, monkeypatch):
    monkeypatch.setattr(artifact_access, "get_db_connection", database.acquire)
    monkeypatch.setattr(authorization, "get_db_connection", database.acquire)
    old_campus, new_campus = await university(database), await university(database)
    owner = await account(database, old_campus, "student")
    peer = await account(database, old_campus, "student")
    administrator = await account(database, old_campus, "super_admin")
    key = r2_key(old_campus, owner)
    session = await chat(database, owner, key, portable=True)
    for denied_user in (peer, administrator):
        with pytest.raises(HTTPException, match="File not found"):
            await artifact_access.require_saved_artifact(key, denied_user)
    with pytest.raises(HTTPException, match="File not found"):
        await artifact_access.require_saved_artifact(r2_key(old_campus, owner), owner)
    await database.execute("UPDATE public.chat_sessions SET deleted_at=now() WHERE id=$1", session)
    with pytest.raises(HTTPException, match="File not found"):
        await artifact_access.require_saved_artifact(key, owner)
    await database.execute("UPDATE public.chat_sessions SET deleted_at=NULL WHERE id=$1", session)
    owner["university_id"] = new_campus
    await artifact_access.require_saved_artifact(key, owner)
    owner["university_id"] = old_campus
    source = await document(database, old_campus, administrator)
    derived = r2_key(old_campus, owner)
    await chat(database, owner, derived, source)
    snip = {
        "content_type": "image/png",
        "extracted_text": json.dumps(
            {
                "source": "reader_snip_v1",
                "document_id": str(source),
                "page_number": 1,
                "rect": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.2},
            }
        ),
    }
    await artifact_access.require_saved_artifact(derived, owner)
    await require_attachment_source(snip, owner)
    await database.execute("UPDATE public.documents SET deleted_at=now() WHERE id=$1", source)
    with pytest.raises(HTTPException, match="File not found"):
        await artifact_access.require_saved_artifact(derived, owner)
    with pytest.raises(HTTPException, match="Document not found"):
        await require_attachment_source(snip, owner)


async def test_account_erasure_uses_exact_keys_and_cleanup_respects_references(
    database, monkeypatch
):
    monkeypatch.setattr(maintenance, "get_db_connection", database.acquire)
    monkeypatch.setattr(storage_retention, "require_db_connection", lambda **_: database.acquire())
    delete = AsyncMock(return_value=True)
    monkeypatch.setattr(maintenance.storage_engine, "delete_object", delete)
    first, second = await university(database), await university(database)
    owner = await account(database, second, "lecturer")
    institutional = await document(database, second, owner)
    historical = r2_key(first, owner)
    current = artifact_key(second, owner.id, uuid4(), "pdf")
    removed = await chat(database, owner, historical)
    await chat(database, owner, historical)
    new_session = await chat(database, owner, current)
    attachment = f"chat/{first}/{owner.id}/{new_session}/{uuid4()}"
    await database.execute(
        "INSERT INTO public.chat_attachments(session_id,user_id,object_key,filename,content_type,byte_size,extracted_text) "
        "VALUES($1,$2,$3,'study.pdf','application/pdf',32,'')",
        new_session,
        owner.id,
        attachment,
    )
    await database.execute("DELETE FROM public.chat_sessions WHERE id=$1", removed)
    await maintenance.cleanup_storage({})
    delete.assert_not_awaited()
    expired_upload = await document(database, second, owner)
    await database.execute(
        "UPDATE public.documents SET upload_expires_at=now()-interval '2 days' WHERE id=$1",
        expired_upload,
    )
    await database.execute(
        "UPDATE public.users SET deleted_at=now()-interval '31 days' WHERE id=$1", owner.id
    )
    await database.execute("SELECT public.purge_soft_deleted_records()")
    assert not await database.fetchval(
        "SELECT EXISTS(SELECT FROM auth.users WHERE id=$1)", owner.id
    )
    assert await database.fetchval(
        "SELECT uploaded_by IS NULL FROM public.documents WHERE id=$1", institutional
    )
    queued = await database.fetch(
        "SELECT object_key FROM public.storage_cleanup_jobs WHERE NOT is_prefix"
    )
    assert {historical, current, attachment} <= {row["object_key"] for row in queued}
    assert f"synthetic/{expired_upload}.pdf" in {row["object_key"] for row in queued}
    uncertain = r2_key(first, owner)
    await storage_retention.schedule_uncommitted_object_cleanup(uncertain)
    await maintenance.cleanup_storage({})
    assert {historical, current, attachment} <= {call.args[0] for call in delete.await_args_list}
    assert uncertain not in {call.args[0] for call in delete.await_args_list}
    await database.execute(
        "UPDATE public.storage_cleanup_jobs SET next_attempt_at=now() WHERE object_key=$1",
        uncertain,
    )
    delete.return_value = False
    await maintenance.cleanup_storage({})
    assert (
        await database.fetchval(
            "SELECT attempts FROM public.storage_cleanup_jobs WHERE object_key=$1", uncertain
        )
        == 1
    )
    await database.execute(
        "UPDATE public.storage_cleanup_jobs SET next_attempt_at=now() WHERE object_key=$1",
        uncertain,
    )
    delete.return_value = True
    await maintenance.cleanup_storage({})
    assert not await database.fetchval(
        "SELECT EXISTS(SELECT FROM public.storage_cleanup_jobs WHERE object_key=$1)", uncertain
    )


async def test_concurrent_confirmations_record_one_job_and_deliver_to_real_redis(
    database, monkeypatch
):
    redis_url = os.environ.get("STORAGE_TEST_REDIS_URL")
    if not redis_url:
        pytest.skip("Requires dedicated loopback Redis")
    target = urlsplit(redis_url)
    if target.hostname != "127.0.0.1" or target.path != "/5":
        pytest.fail("Storage tests require dedicated Redis DB 5 on loopback")
    monkeypatch.setattr(library, "require_db_connection", lambda **_: database.acquire())
    monkeypatch.setattr(job_outbox, "get_db_connection", database.acquire)
    monkeypatch.setattr(settings, "ENABLE_INGESTION", True)
    monkeypatch.setattr(settings, "GOOGLE_ZDR_CONFIRMED", True)
    monkeypatch.setattr(settings, "UPSTASH_REDIS_URL", None)
    monkeypatch.setattr(settings, "REDIS_URL", redis_url)
    campus = await university(database)
    owner = await account(database, campus, "university_admin")
    peer = await account(database, campus, "lecturer")
    uid = await document(database, campus, owner)
    await database.execute(
        "UPDATE public.documents SET upload_expires_at=now()+interval '15 minutes' WHERE id=$1", uid
    )
    assert not await database.fetchval(
        "SELECT public.claim_document_ingestion($1,$2)", uid, uuid4()
    )
    ready = asyncio.Event()
    waiters = 0

    async def verify(key, size, mime):
        nonlocal waiters
        waiters += 1
        if waiters == 2:
            ready.set()
        async with asyncio.timeout(5):
            await ready.wait()
        assert (key, size, mime) == (f"synthetic/{uid}.pdf", 32, "application/pdf")
        return '"verified-fixture"'

    monkeypatch.setattr(library.storage_engine, "verify_document_upload", verify)
    with pytest.raises(HTTPException, match="Upload not found"):
        await library.confirm_document_upload(str(uid), peer)
    responses = await asyncio.gather(
        *(library.confirm_document_upload(str(uid), owner) for _ in range(2))
    )
    job = responses[0].job_id
    assert job is not None and job == responses[1].job_id
    assert (
        await database.fetchval(
            "SELECT count(*) FROM public.background_jobs WHERE document_id=$1", uid
        )
        == 1
    )
    assert (
        await database.fetchval(
            "SELECT status FROM public.background_jobs WHERE document_id=$1", uid
        )
        == "delivered"
    )
    async with Redis.from_url(redis_url) as redis:
        assert await redis.exists(f"arq:job:{job}") == 1
        assert await redis.zscore("arq:queue", job) is not None
    assert await database.fetchval("SELECT public.claim_document_ingestion($1,$2)", uid, uuid4())


async def test_storage_rebind_is_atomic_and_preserves_saved_links_and_shared_refs(
    database, monkeypatch
):
    monkeypatch.setattr(artifact_access, "get_db_connection", database.acquire)
    campus = await university(database)
    owner = await account(database, campus, "student")
    peer = await account(database, campus, "student")
    doc = await document(database, campus, owner)
    original = f"synthetic/{doc}.pdf"
    canonical_doc = document_key(campus, doc, "pdf")
    item = uuid4()
    legacy_artifact = f"artifacts/{campus}/{owner.id}/pdf/{item}.pdf"
    canonical_artifact = artifact_key(campus, owner.id, item, "pdf")
    first = await chat(database, owner, legacy_artifact, doc)
    await chat(database, owner, legacy_artifact, doc)
    attachment = uuid4()
    old_attachment = f"chat/{campus}/{owner.id}/{first}/{attachment}"
    new_attachment = attachment_key(campus, owner.id, first, attachment, "image/png")
    await database.execute(
        "INSERT INTO public.chat_attachments(id,session_id,user_id,object_key,filename,content_type,byte_size,extracted_text) "
        "VALUES($1,$2,$3,$4,'drawing.png','image/png',32,'')",
        attachment,
        first,
        owner.id,
        old_attachment,
    )
    for old, new, kind, record, user_id, session_id in (
        (original, canonical_doc, "original", doc, None, None),
        (legacy_artifact, canonical_artifact, "artifact", item, owner.id, None),
        (old_attachment, new_attachment, "attachment", attachment, owner.id, first),
    ):
        await database.execute(
            """INSERT INTO public.r2_storage_moves
                (source_bucket,destination_bucket,source_key,destination_key,kind,
                 university_id,record_id,owner_id,session_id,byte_size,sha256,
                 source_etag,destination_etag,state,verified_at)
                VALUES('pansgpt-library-staging','pansgpt-staging',$1,$2,$3,$4,$5,$6,$7,32,
                       repeat('a',64),'source','destination','verified',now())""",
            old,
            new,
            kind,
            campus,
            record,
            user_id,
            session_id,
        )
    # Prior cases can leave isolated synthetic outbox rows for their own assertions.
    await database.execute(
        "UPDATE public.background_jobs SET status='completed' WHERE status='delivered'"
    )
    await database.execute(
        "UPDATE public.documents SET ingestion_lock_id=NULL WHERE embedding_status='processing'"
    )
    await database.execute(
        "INSERT INTO public.storage_cleanup_jobs(object_key) VALUES($1)", original
    )
    with pytest.raises(asyncpg.PostgresError, match="conflicts"):
        await database.fetchval("SELECT public.rebind_r2_storage_moves()")
    assert await artifact_access.require_saved_artifact(legacy_artifact, owner) == legacy_artifact
    await database.execute("DELETE FROM public.storage_cleanup_jobs WHERE object_key=$1", original)
    assert await database.fetchval("SELECT public.rebind_r2_storage_moves()") == 3
    assert await database.fetchval("SELECT public.rebind_r2_storage_moves()") == 0
    assert (
        await database.fetchval("SELECT storage_key FROM public.documents WHERE id=$1", doc)
        == canonical_doc
    )
    await database.execute("UPDATE public.documents SET course_code='PCL 499' WHERE id=$1", doc)
    assert (
        await database.fetchval("SELECT storage_key FROM public.documents WHERE id=$1", doc)
        == canonical_doc
    )
    assert (
        await database.fetchval(
            "SELECT object_key FROM public.chat_attachments WHERE id=$1", attachment
        )
        == new_attachment
    )
    assert (
        await artifact_access.require_saved_artifact(legacy_artifact, owner) == canonical_artifact
    )
    with pytest.raises(HTTPException, match="File not found"):
        await artifact_access.require_saved_artifact(legacy_artifact, peer)
    assert (
        await database.fetchval(
            "SELECT count(*) FROM public.chat_messages WHERE tool_calls->'artifacts' @> "
            "jsonb_build_array(jsonb_build_object('storage_key',$1::text))",
            canonical_artifact,
        )
        == 2
    )
    assert await database.fetchval("SELECT public.rebind_r2_storage_moves(true)") == 3
    assert await database.fetchval("SELECT public.rebind_r2_storage_moves(true)") == 0
    assert await artifact_access.require_saved_artifact(legacy_artifact, owner) == legacy_artifact
