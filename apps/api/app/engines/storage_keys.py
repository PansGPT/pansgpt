"""Storage addresses and historical key compatibility. Ownership lives in PostgreSQL."""

import re
from uuid import UUID, uuid4

DOCUMENT_EXTENSIONS = frozenset({"pdf", "doc", "docx", "ppt", "pptx"})
ARTIFACT_EXTENSIONS = {"docs": "docx", "pdf": "pdf", "pptx": "pptx", "md": "md"}
ATTACHMENT_EXTENSIONS = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
    "text/plain": "txt",
    "text/markdown": "md",
    "text/csv": "csv",
    "image/png": "png",
    "image/jpeg": "jpg",
}
_UUID = r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"
_CANONICAL = re.compile(
    rf"{_UUID}/(?:shared/documents/{_UUID}/(?:original\.(?:docx?|pptx?|pdf)|converted\.pdf)"
    rf"|private/{_UUID}/(?:chat/{_UUID}/{_UUID}\.(?:pdf|docx|pptx|txt|md|csv|png|jpg)"
    rf"|artifacts/{_UUID}\.(?:docx|pdf|pptx|md)))"
)
_LEGACY_ARTIFACT = re.compile(
    rf"(?:artifacts/({_UUID})/({_UUID})|universities/({_UUID})/artifacts)"
    r"/(docs|pdf|pptx|md)/[A-Za-z0-9_.-]+"
)


def _identifier(value: str | UUID) -> str:
    try:
        return str(UUID(str(value)))
    except ValueError as exc:
        raise ValueError("Storage identifiers must be UUIDs.") from exc


def _extension(value: str, allowed: frozenset[str]) -> str:
    extension = value.removeprefix(".").lower()
    if extension not in allowed:
        raise ValueError("Unsupported storage extension.")
    return extension


def document_key(university: str | UUID, document: str | UUID, extension: str) -> str:
    return f"{_identifier(university)}/shared/documents/{_identifier(document)}/original.{_extension(extension, DOCUMENT_EXTENSIONS)}"


def converted_key(university: str | UUID, document: str | UUID) -> str:
    return f"{_identifier(university)}/shared/documents/{_identifier(document)}/converted.pdf"


def attachment_key(
    university: str | UUID,
    owner: str | UUID,
    session: str | UUID,
    attachment: str | UUID,
    mime_type: str,
) -> str:
    if mime_type not in ATTACHMENT_EXTENSIONS:
        raise ValueError("Unsupported attachment type.")
    return (
        f"{_identifier(university)}/private/{_identifier(owner)}/chat/{_identifier(session)}/"
        f"{_identifier(attachment)}.{ATTACHMENT_EXTENSIONS[mime_type]}"
    )


def artifact_key(university: str | UUID, owner: str | UUID, artifact: str | UUID, ext: str) -> str:
    return (
        f"{_identifier(university)}/private/{_identifier(owner)}/artifacts/"
        f"{_identifier(artifact)}.{_extension(ext, frozenset(ARTIFACT_EXTENSIONS.values()))}"
    )


def new_artifact_key(
    format_type: str,
    file_extension: str,
    artifact_id: str | None = None,
    university_id: str | None = None,
    user_id: str | None = None,
) -> str:
    if not university_id or not user_id:
        raise ValueError("University and owner are required for generated artifacts.")
    if ARTIFACT_EXTENSIONS.get(format_type) != file_extension.removeprefix(".").lower():
        raise ValueError("Artifact format does not match the file extension.")
    return artifact_key(university_id, user_id, artifact_id or uuid4(), file_extension)


def is_canonical(key: str) -> bool:
    return _CANONICAL.fullmatch(key) is not None


def artifact_university(key: str, owner: UUID) -> UUID | None:
    parts = key.split("/")
    if is_canonical(key) and len(parts) == 5 and parts[3] == "artifacts":
        return UUID(parts[0]) if UUID(parts[2]) == owner else None
    legacy = _LEGACY_ARTIFACT.fullmatch(key)
    if legacy and ".." not in key:
        campus, recorded_owner, nested_campus, format_type = legacy.groups()
        if key.endswith(f".{ARTIFACT_EXTENSIONS[format_type]}") and (
            recorded_owner is None or UUID(recorded_owner) == owner
        ):
            return UUID(campus or nested_campus)
    return None


def matches_attachment(key: str, owner: UUID, session: UUID, attachment: UUID) -> bool:
    parts = key.split("/")
    if is_canonical(key) and len(parts) == 6 and parts[3] == "chat":
        return (UUID(parts[2]), UUID(parts[4]), UUID(parts[5].split(".")[0])) == (
            owner,
            session,
            attachment,
        )
    if len(parts) == 5 and parts[0] == "chat":
        try:
            _, saved_owner, saved_session, saved_attachment = map(UUID, parts[1:])
            return (saved_owner, saved_session, saved_attachment) == (owner, session, attachment)
        except ValueError:
            return False
    return False
