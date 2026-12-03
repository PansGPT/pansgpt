import hashlib
import io
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from botocore.exceptions import ClientError

from app.core.config import Settings, settings
from app.engines.storage import R2StorageEngine
from app.engines.storage_keys import (
    artifact_key,
    artifact_university,
    attachment_key,
    document_key,
    matches_attachment,
)
from app.engines.storage_migration import Move, copy_verified


def test_canonical_and_legacy_private_key_shapes_do_not_infer_current_affiliation():
    campus, other_campus, owner, peer, session, item = (uuid4() for _ in range(6))
    key = attachment_key(campus, owner, session, item, "image/png")
    assert key == f"{campus}/private/{owner}/chat/{session}/{item}.png"
    assert matches_attachment(key, owner, session, item)
    assert not matches_attachment(key, peer, session, item)
    assert matches_attachment(f"chat/{other_campus}/{owner}/{session}/{item}", owner, session, item)
    key = artifact_key(campus, owner, item, "pptx")
    assert artifact_university(key, owner) == campus
    assert artifact_university(key, peer) is None
    assert artifact_university(f"universities/{campus}/artifacts/pptx/{item}.pptx", owner) == campus


def test_bucket_routing_keeps_legacy_addresses_and_requires_explicit_cutover(monkeypatch):
    engine = R2StorageEngine()
    canonical = document_key(uuid4(), uuid4(), "pdf")
    legacy = "universities/synthetic/courses/topic/original/old.pdf"
    assert (
        engine.bucket_for_key(canonical) == engine.bucket_for_key(legacy) == settings.r2_bucket_name
    )
    monkeypatch.setattr(settings, "ENVIRONMENT", "staging")
    with pytest.raises(RuntimeError, match="explicit bucket"):
        engine.bucket_for_key(canonical)
    monkeypatch.setattr(settings, "CLOUDFLARE_R2_CANONICAL_BUCKET", "pansgpt-staging")
    with pytest.raises(ValueError, match="credential"):
        engine.bucket_for_key(canonical)
    monkeypatch.setattr(settings, "CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID", "synthetic")
    monkeypatch.setattr(settings, "CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY", "synthetic")
    assert engine.bucket_for_key(canonical) == "pansgpt-staging"
    assert engine.bucket_for_key(legacy) == settings.r2_bucket_name


def shared_staging_settings(**overrides):
    values = {
        "CLOUDFLARE_R2_ENDPOINT": "https://synthetic.r2.cloudflarestorage.com",
        "CLOUDFLARE_R2_ACCESS_KEY_ID": "legacy-key",
        "CLOUDFLARE_R2_SECRET_ACCESS_KEY": "legacy-secret",
        "CLOUDFLARE_R2_CANONICAL_BUCKET": "pansgpt-staging",
        "CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID": "canonical-key",
        "CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY": "canonical-secret",
        **overrides,
    }
    return Settings(_env_file=None, **values)


def test_development_routes_shared_storage_with_real_auth(monkeypatch):
    from app.engines import storage

    config = shared_staging_settings()
    monkeypatch.setattr(storage, "settings", config)
    engine = R2StorageEngine()
    canonical = document_key(uuid4(), uuid4(), "pdf")
    assert engine.bucket_for_key(canonical) == "pansgpt-staging"
    assert engine.bucket_for_key("universities/synthetic/original.pdf") == "pansgpt-library-staging"
    assert config.local_dev_enabled is False


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"LOCAL_DEV_MODE": True}, "real auth"),
        ({"CLOUDFLARE_R2_BUCKET_STAGING": "pansgpt-library-production"}, "production R2 bucket"),
        ({"CLOUDFLARE_R2_CANONICAL_BUCKET": "pansgpt-production"}, "configured environment"),
        ({"ENVIRONMENT": "production"}, "configured environment"),
        (
            {"CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY": "legacy-secret"},
            "bucket-scoped credential",
        ),
        ({"CLOUDFLARE_R2_CANONICAL_BUCKET": ""}, "require a canonical bucket name"),
        ({"CLOUDFLARE_R2_ENDPOINT": "http://synthetic.r2.cloudflarestorage.com"}, "private S3"),
    ],
)
def test_shared_storage_rejects_unsafe_configuration(overrides, error):
    with pytest.raises(ValueError, match=error):
        shared_staging_settings(**overrides)


class Bucket:
    def __init__(self, data=None):
        self.data = data
        self.etag = '"fixture-etag"'

    async def head_object(self, **where):
        return {
            "ContentLength": len(self.data),
            "ETag": self.etag,
            "ContentType": "application/pdf",
        }

    async def get_object(self, *, IfMatch, **where):
        assert IfMatch == self.etag
        body = AsyncMock()
        body.read.side_effect = io.BytesIO(self.data).read
        return {"Body": body}

    async def put_object(self, *, Body, IfNoneMatch, ContentLength, **where):
        assert IfNoneMatch == "*" and ContentLength == len(Body)
        if self.data is not None:
            raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
        self.data = Body


@pytest.mark.parametrize("resumed", [False, True])
async def test_copy_witness_matches_bytes_and_is_idempotent(resumed):
    data = b"%PDF-1.7 fixture"
    source, destination = Bucket(data), Bucket(data if resumed else None)
    move = Move(
        "pansgpt-library-staging",
        "universities/fixture.pdf",
        "pansgpt-staging",
        document_key(uuid4(), uuid4(), "pdf"),
        len(data),
    )
    result = await copy_verified(source, destination, move)
    assert result.sha256 == hashlib.sha256(data).hexdigest()
    assert result == await copy_verified(source, destination, move)
    assert source.data == destination.data == data


async def test_same_size_collision_preserves_both_versions():
    source, destination = Bucket(b"original"), Bucket(b"collision"[:8])
    move = Move(
        "pansgpt-library-staging",
        "universities/fixture.pdf",
        "pansgpt-staging",
        document_key(uuid4(), uuid4(), "pdf"),
        8,
    )
    with pytest.raises(ValueError, match="contents differ"):
        await copy_verified(source, destination, move)
    assert source.data == b"original" and destination.data == b"collisio"


async def test_copy_resumes_when_put_committed_but_reply_was_lost(monkeypatch):
    source, destination = Bucket(b"original"), Bucket()
    put = destination.put_object

    async def lost_reply(**request):
        await put(**request)
        raise TimeoutError("synthetic missing reply")

    move = Move(
        "pansgpt-library-staging",
        "universities/fixture.pdf",
        "pansgpt-staging",
        document_key(uuid4(), uuid4(), "pdf"),
        8,
    )
    monkeypatch.setattr(destination, "put_object", lost_reply)
    with pytest.raises(TimeoutError):
        await copy_verified(source, destination, move)
    monkeypatch.setattr(destination, "put_object", put)
    assert (await copy_verified(source, destination, move)).sha256 == hashlib.sha256(
        b"original"
    ).hexdigest()
