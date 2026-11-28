# ==============================================================================
# Cloudflare R2 Storage Engine (Phase 5)
# S3-compatible async object storage for university lecture materials & notes
# ==============================================================================
import re
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Any
from urllib.parse import urlsplit

import aioboto3
from botocore.config import Config
from botocore.exceptions import ClientError  # [LEFTOVER FIX]

from app.core.config import settings
from app.engines.storage_keys import is_canonical


def sanitize_filename_part(text: str) -> str:
    """Sanitize directory and file components for safe R2 storage paths."""
    clean = re.sub(r"[^\w\-_.]", "_", text.strip())
    return clean.lower()


DEFAULT_UNIVERSITY_ID = "01a07664-7a69-7ce0-ad6a-b219462cbde3"


class R2StorageEngine:
    def __init__(self) -> None:
        self._session = aioboto3.Session()
        self._client_config = Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            retries={"max_attempts": 3, "mode": "standard"},
        )

    @property
    def is_configured(self) -> bool:
        return bool(settings.r2_endpoint_url and settings.r2_access_key and settings.r2_secret_key)

    @asynccontextmanager
    async def get_client(self, *, canonical: bool = False) -> AsyncIterator[Any]:
        """Async context manager yielding an aioboto3 s3 client."""
        if not self.is_configured:
            raise RuntimeError(
                "Cloudflare R2 is not configured. Missing endpoint, access key, or secret key."
            )
        async with self._session.client(
            "s3",
            endpoint_url=settings.r2_endpoint_url,
            aws_access_key_id=settings.CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID
            if canonical
            else settings.r2_access_key,
            aws_secret_access_key=settings.CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY
            if canonical
            else settings.r2_secret_key,
            config=self._client_config,
        ) as client:
            yield client

    def bucket_for_key(self, key: str) -> str:
        if not is_canonical(key):
            return settings.r2_bucket_name
        if bucket := settings.r2_canonical_bucket:
            return bucket
        if settings.ENVIRONMENT in {"staging", "production"}:
            raise RuntimeError(
                "Canonical storage requires an explicit bucket on hosted deployments."
            )
        return settings.r2_bucket_name

    def client_for_key(self, key: str) -> AbstractAsyncContextManager[Any]:
        if self.bucket_for_key(key) != settings.r2_bucket_name:
            return self.get_client(canonical=True)
        return self.get_client()

    async def check_buckets(self) -> None:
        async with self.get_client() as client:
            await client.head_bucket(Bucket=settings.r2_bucket_name)
        if bucket := settings.r2_canonical_bucket:
            if bucket == settings.r2_bucket_name:
                raise ValueError("Legacy and canonical R2 routes require distinct buckets.")
            async with self.get_client(canonical=True) as client:
                await client.head_bucket(Bucket=bucket)

    async def generate_presigned_put_url(
        self,
        key: str,
        content_type: str = "application/pdf",
        expires_in: int = 900,
        *,
        content_length: int,
    ) -> str:
        """Generate time-limited presigned URL for direct browser/client upload."""
        async with self.client_for_key(key) as s3:
            params = {
                "Bucket": self.bucket_for_key(key),
                "Key": key,
                "ContentType": content_type,
                "ContentLength": content_length,
                "IfNoneMatch": "*",
            }
            url = await s3.generate_presigned_url(
                ClientMethod="put_object",
                Params=params,
                ExpiresIn=expires_in,
            )
            return url

    async def verify_document_upload(self, key: str, size: int, mime_type: str) -> str | None:
        """Verify the immutable upload and take a conditional, bounded type probe."""
        signatures = {
            "application/pdf": b"%PDF-",
            "application/msword": b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",
            "application/vnd.ms-powerpoint": b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": b"PK\x03\x04",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation": b"PK\x03\x04",
        }
        signature = signatures.get(mime_type)
        if signature is None or not len(signature) <= size <= settings.MAX_UPLOAD_MB * 1024 * 1024:
            raise ValueError("Invalid document upload")
        try:
            async with self.client_for_key(key) as s3:
                target = {"Bucket": self.bucket_for_key(key), "Key": key}
                head = await s3.head_object(**target)
                etag = head.get("ETag")
                if (
                    not etag
                    or head.get("ContentLength") != size
                    or head.get("ContentType") != mime_type
                ):
                    raise ValueError("Upload does not match its reservation")
                probe = await s3.get_object(
                    **target,
                    IfMatch=etag,
                    Range=f"bytes=0-{len(signature) - 1}",
                )
                body = probe["Body"]
                # The SDK context enters the transport response. Reads stay on
                # its streaming wrapper to keep the probe bounded.
                async with body:
                    sample = bytearray()
                    while len(sample) < len(signature):
                        chunk = await body.read(len(signature) - len(sample))
                        if not chunk:
                            break
                        sample.extend(chunk)
                    if sample != signature:
                        raise ValueError("Upload does not match the declared file type")
                return str(etag)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in {"404", "NoSuchKey", "NotFound"}:
                return None
            raise

    async def generate_presigned_get_url(
        self,
        key: str,
        expires_in: int = 900,
    ) -> str:
        """Generate time-limited presigned URL for edge PDF streaming."""
        async with self.client_for_key(key) as s3:
            params = {
                "Bucket": self.bucket_for_key(key),
                "Key": key,
            }
            url = await s3.generate_presigned_url(
                ClientMethod="get_object",
                Params=params,
                ExpiresIn=expires_in,
            )
            return url

    async def download_bytes(self, key: str, *, max_bytes: int | None = None) -> bytes:
        """Download raw bytes of an object from R2."""
        async with self.client_for_key(key) as s3:
            response = await s3.get_object(
                Bucket=self.bucket_for_key(key),
                Key=key,
            )
            body = response["Body"]
            async with body:
                if max_bytes is None:
                    return await body.read()
                if int(response.get("ContentLength", 0)) > max_bytes:
                    raise ValueError("Object exceeds the download limit.")
                chunks: list[bytes] = []
                total = 0
                while chunk := await body.read(min(1024 * 1024, max_bytes - total + 1)):
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError("Object exceeds the download limit.")
                    chunks.append(chunk)
                return b"".join(chunks)

    async def upload_bytes(
        self,
        key: str,
        data: bytes,
        content_type: str = "application/pdf",
    ) -> None:
        """Direct upload of bytes to R2."""
        async with self.client_for_key(key) as s3:
            await s3.put_object(
                Bucket=self.bucket_for_key(key),
                Key=key,
                Body=data,
                ContentType=content_type,
            )

    async def get_object_size(self, key: str) -> int | None:  # [LEFTOVER FIX]
        """Return stored bytes from HEAD; only a missing object returns None. [LEFTOVER FIX]"""
        try:  # [LEFTOVER FIX]
            async with self.client_for_key(key) as s3:  # [LEFTOVER FIX]
                response = await s3.head_object(  # [LEFTOVER FIX]
                    Bucket=self.bucket_for_key(key),  # [LEFTOVER FIX]
                    Key=key,  # [LEFTOVER FIX]
                )  # [LEFTOVER FIX]
                return int(response["ContentLength"])  # [LEFTOVER FIX]
        except ClientError as exc:  # [LEFTOVER FIX]
            if exc.response.get("Error", {}).get("Code") in {  # [LEFTOVER FIX]
                "404",  # [LEFTOVER FIX]
                "NoSuchKey",  # [LEFTOVER FIX]
                "NotFound",  # [LEFTOVER FIX]
            }:  # [LEFTOVER FIX]
                return None  # [LEFTOVER FIX]
            raise  # [LEFTOVER FIX]

    async def object_exists(self, key: str) -> bool:
        """Check if an object exists in the active bucket."""
        try:
            async with self.client_for_key(key) as s3:
                await s3.head_object(
                    Bucket=self.bucket_for_key(key),
                    Key=key,
                )
                return True
        except Exception:
            return False

    async def delete_object(self, key: str) -> bool:
        """Delete an object from R2."""
        try:
            async with self.client_for_key(key) as s3:
                await s3.delete_object(
                    Bucket=self.bucket_for_key(key),
                    Key=key,
                )
                return True
        except Exception:
            return False

    async def put_bucket_cors(self, allowed_origins: list[str]) -> bool:
        """Apply the minimal browser upload and signed download CORS policy."""
        if not allowed_origins:
            raise ValueError("Provide exact approved browser origins.")
        for origin in allowed_origins:
            parsed = urlsplit(origin)
            if (
                parsed.scheme not in {"https", "http"}
                or not parsed.hostname
                or "*" in origin
                or parsed.username
                or origin != f"{parsed.scheme}://{parsed.netloc}"
            ):
                raise ValueError("Provide exact approved browser origins.")
        cors_configuration = {
            "CORSRules": [
                {
                    "AllowedHeaders": ["Content-Type", "If-None-Match"],
                    "AllowedMethods": ["PUT"],
                    "AllowedOrigins": allowed_origins,
                },
                {"AllowedMethods": ["GET"], "AllowedOrigins": allowed_origins},
            ]
        }
        try:
            async with self.get_client() as s3:
                await s3.put_bucket_cors(
                    Bucket=settings.r2_bucket_name,
                    CORSConfiguration=cors_configuration,
                )
                return True
        except Exception:
            return False


storage_engine = R2StorageEngine()
r2_storage = storage_engine
