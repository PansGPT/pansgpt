"""Checks the signed browser contract and conditional upload verification."""

from contextlib import asynccontextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit

import pytest
from botocore.exceptions import ClientError
from httpx import AsyncClient

from app.core.config import settings
from app.engines.storage import R2StorageEngine


async def test_upload_signs_exact_length_type_and_create_only_condition(monkeypatch):
    monkeypatch.setattr(settings, "CLOUDFLARE_R2_ENDPOINT", "https://storage.example.invalid")
    monkeypatch.setattr(settings, "CLOUDFLARE_R2_ACCESS_KEY_ID", "synthetic-signing-key")
    monkeypatch.setattr(settings, "CLOUDFLARE_R2_SECRET_ACCESS_KEY", "synthetic-signing-secret")
    url = await R2StorageEngine().generate_presigned_put_url(
        "synthetic/lecture.pdf", content_length=92
    )
    query = parse_qs(urlsplit(url).query)
    assert query["X-Amz-Expires"] == ["900"]
    assert query["X-Amz-SignedHeaders"] == ["content-length;content-type;host;if-none-match"]


@pytest.fixture
def upload_object(monkeypatch):
    engine = R2StorageEngine()
    client = AsyncMock()
    body = AsyncMock()
    body.__aenter__.return_value = body
    body.read.side_effect = [b"%P", b"DF-"]
    client.head_object.return_value = {
        "ETag": '"recorded-version"',
        "ContentLength": 92,
        "ContentType": "application/pdf",
    }
    client.get_object.return_value = {"Body": body}

    @asynccontextmanager
    async def get_client():
        yield client

    monkeypatch.setattr(engine, "get_client", get_client)
    return engine, client, body


async def test_partial_reads_verify_the_exact_head_version(upload_object):
    engine, client, body = upload_object
    assert await engine.verify_document_upload("lecture.pdf", 92, "application/pdf") == (
        '"recorded-version"'
    )
    assert client.get_object.call_args.kwargs["IfMatch"] == '"recorded-version"'
    assert client.get_object.call_args.kwargs["Range"] == "bytes=0-4"
    body.__aexit__.assert_awaited_once()


@pytest.mark.parametrize(
    "field,value",
    [("ContentLength", 91), ("ContentType", "text/plain"), ("ETag", None)],
)
async def test_rejects_wrong_size_type_or_missing_version(upload_object, field, value):
    engine, client, _ = upload_object
    client.head_object.return_value[field] = value
    with pytest.raises(ValueError, match="reservation"):
        await engine.verify_document_upload("lecture.pdf", 92, "application/pdf")
    client.get_object.assert_not_awaited()


async def test_rejects_claimed_pdf_with_non_pdf_bytes(upload_object):
    engine, _, body = upload_object
    body.read.side_effect = [b"hello"]
    with pytest.raises(ValueError, match="declared file type"):
        await engine.verify_document_upload("lecture.pdf", 92, "application/pdf")


async def test_missing_upload_can_be_distinguished_from_storage_failure(upload_object):
    engine, client, _ = upload_object
    client.head_object.side_effect = ClientError({"Error": {"Code": "404"}}, "HeadObject")
    assert await engine.verify_document_upload("lecture.pdf", 92, "application/pdf") is None
    client.head_object.side_effect = ClientError({"Error": {"Code": "403"}}, "HeadObject")
    with pytest.raises(ClientError):
        await engine.verify_document_upload("lecture.pdf", 92, "application/pdf")


async def test_changed_object_during_probe_is_never_verified(upload_object):
    engine, client, _ = upload_object
    client.get_object.side_effect = ClientError({"Error": {"Code": "412"}}, "GetObject")
    with pytest.raises(ClientError):
        await engine.verify_document_upload("lecture.pdf", 92, "application/pdf")


async def test_bucket_cors_limits_browser_methods_and_rejects_wildcard_origins(upload_object):
    engine, client, _ = upload_object
    with pytest.raises(ValueError):
        await engine.put_bucket_cors(["https://*.vercel.app"])
    client.put_bucket_cors.assert_not_awaited()
    origins = ["https://pansgpt-web.vercel.app"]
    assert await engine.put_bucket_cors(origins)
    assert client.put_bucket_cors.call_args.kwargs["CORSConfiguration"]["CORSRules"] == [
        {
            "AllowedOrigins": origins,
            "AllowedMethods": ["PUT"],
            "AllowedHeaders": ["Content-Type", "If-None-Match"],
        },
        {"AllowedOrigins": origins, "AllowedMethods": ["GET"]},
    ]


@pytest.mark.live
async def test_signed_put_and_conditional_reads_on_loopback_s3_fixture(monkeypatch, request):
    """Exercise the real HTTP client against a synthetic S3-compatible wire contract."""
    if not request.config.getoption("--allow-live-services"):
        pytest.skip("Run separately with loopback HTTP connections enabled.")
    objects: dict[str, bytes] = {}
    etag = '"synthetic-fixture"'
    content_type = "application/pdf"
    original = b"%PDF-1.7 Synthetic fixture"

    class StorageHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def respond(self, status, *, payload=b"", length=None, head=False):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload) if length is None else length))
            self.send_header("ETag", etag)
            self.end_headers()
            if not head and payload:
                self.wfile.write(payload)

        def do_PUT(self):
            key = urlsplit(self.path).path
            length = int(self.headers["Content-Length"])
            payload = self.rfile.read(length)
            if self.headers["If-None-Match"] != "*" or self.headers["Content-Type"] != content_type:
                self.respond(403)
            elif key in objects:
                self.respond(412)
            else:
                objects[key] = payload
                self.respond(200)

        def do_HEAD(self):
            stored = objects.get(self.path)
            self.respond(200 if stored else 404, length=len(stored or b""), head=True)

        def do_GET(self):
            if self.headers["If-Match"] != etag or self.headers["Range"] != "bytes=0-4":
                self.respond(412)
            else:
                self.respond(206, payload=objects[self.path][:5])

    with ThreadingHTTPServer(("127.0.0.1", 0), StorageHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        monkeypatch.setattr(
            settings, "CLOUDFLARE_R2_ENDPOINT", f"http://127.0.0.1:{server.server_port}"
        )
        monkeypatch.setattr(settings, "CLOUDFLARE_R2_ACCESS_KEY_ID", "synthetic-signing-key")
        monkeypatch.setattr(settings, "CLOUDFLARE_R2_SECRET_ACCESS_KEY", "synthetic-signing-secret")
        try:
            engine = R2StorageEngine()
            url = await engine.generate_presigned_put_url(
                "fixture.pdf", content_length=len(original)
            )
            headers = {"Content-Type": content_type, "If-None-Match": "*"}
            async with AsyncClient(trust_env=False) as client:
                assert (await client.put(url, content=original, headers=headers)).status_code == 200
                assert (await client.put(url, content=original, headers=headers)).status_code == 412
                assert (
                    await client.put(url, content=b"x" * len(original), headers=headers)
                ).status_code == 412
            assert list(objects.values()) == [original]
            assert (
                await engine.verify_document_upload("fixture.pdf", len(original), content_type)
                == etag
            )
        finally:
            server.shutdown()
            thread.join(timeout=5)
