"""Check a dedicated Windows staging worker dotenv without opening network connections."""

import argparse
import ast
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from dotenv import dotenv_values

REPO = Path(__file__).resolve().parents[1]
STAGING_REF = "nrzbjhqtcxlfiyvoeanb"
STAGING_BUCKET = "pansgpt-library-staging"
STAGING_CAPACITY_SCOPE = "pansgpt-staging"
REQUIRED = (
    "DATABASE_URL",
    "SUPABASE_URL",
    "SUPABASE_ANON_KEY",
    "SUPABASE_SERVICE_ROLE_KEY",
    "GEMINI_API_KEY",
    "CLOUDFLARE_R2_ACCESS_KEY_ID",
    "CLOUDFLARE_R2_SECRET_ACCESS_KEY",
)
EXPLICIT = {
    "ENVIRONMENT": "staging",
    "LOCAL_DEV_MODE": "false",
    "EMBEDDER_FAKE_MODE": "false",
    "VISION_FAKE_MODE": "false",
    "ENABLE_AI": "true",
    "ENABLE_INGESTION": "true",
    "ENABLE_QUIZ": "true",
    "ENABLE_GOVERNANCE": "true",
    "ENABLE_QUIZ_INVENTORY": "false",
    "AI_CAPACITY_ENABLED": "true",
    "CHAT_ACTION_RATE_LIMIT_ENABLED": "true",
    "AI_CAPACITY_SCOPE": STAGING_CAPACITY_SCOPE,
    "CLOUDFLARE_R2_BUCKET_STAGING": STAGING_BUCKET,
    "GEMINI_EMBEDDING_MODEL": "gemini-embedding-2",
    "GEMINI_EMBEDDING_DIMENSIONS": "1536",
}


def app_setting_names() -> set[str]:
    source = (REPO / "apps/api/app/core/config.py").read_text(encoding="utf-8")
    settings = next(
        node
        for node in ast.parse(source).body
        if isinstance(node, ast.ClassDef) and node.name == "Settings"
    )
    return {
        field.target.id
        for field in settings.body
        if isinstance(field, ast.AnnAssign) and isinstance(field.target, ast.Name)
    }


def usable_secret(value: str) -> bool:
    return bool(
        value and not value.lower().startswith(("placeholder", "example", "your-", "dummy"))
    )


def check_targets(values: dict[str, str], env_dir: Path, redis_host: str) -> list[str]:
    problems = []
    database = urlsplit(values.get("DATABASE_URL", ""))
    db_host = database.hostname or ""
    pg_user = unquote(database.username or "")
    pg_query = parse_qs(database.query)
    ca = pg_query.get("sslrootcert", [""])[0]
    expected_database = db_host == f"db.{STAGING_REF}.supabase.co" or (
        db_host.endswith(".pooler.supabase.com") and pg_user.endswith(f".{STAGING_REF}")
    )
    if (
        database.scheme not in {"postgres", "postgresql"}
        or not expected_database
        or database.path != "/postgres"
        or not database.port
        or database.port not in {5432, 6543}
        or not pg_user
        or not usable_secret(unquote(database.password or ""))
        or pg_query.get("sslmode") != ["verify-full"]
        or not ca
        or not (env_dir / ca).is_file()
    ):
        problems.append(
            "DATABASE_URL must identify staging Postgres with verify-full and the trusted project CA"
        )
    auth = urlsplit(values.get("SUPABASE_URL", ""))
    if (
        auth.scheme != "https"
        or auth.netloc != f"{STAGING_REF}.supabase.co"
        or auth.path not in {"", "/"}
    ):
        problems.append("SUPABASE_URL must identify the documented staging project")

    configured = [values[name] for name in ("UPSTASH_REDIS_URL", "REDIS_URL") if values.get(name)]
    redis = urlsplit(configured[0] if configured else "")
    if (
        len(configured) != 1
        or not redis_host.endswith(".upstash.io")
        or redis.hostname != redis_host
        or redis.scheme != "rediss"
        or redis.port != 6379
        or redis.path not in {"", "/", "/0"}
        or redis.query
        or not usable_secret(unquote(redis.password or ""))
    ):
        problems.append(
            "Use one TLS Redis DSN for the dashboard-verified staging-only Upstash database"
        )

    r2 = urlsplit(values.get("CLOUDFLARE_R2_ENDPOINT", ""))
    if (
        r2.scheme != "https"
        or not (r2.hostname or "").endswith(".r2.cloudflarestorage.com")
        or r2.path not in {"", "/"}
        or r2.username is not None
        or r2.port not in {None, 443}
        or r2.query
        or r2.fragment
        or values.get("R2_PUBLIC_DOMAIN")
    ):
        problems.append(
            "Configure a private HTTPS Cloudflare R2 endpoint and keep R2_PUBLIC_DOMAIN empty"
        )
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument(
        "--redis-host", required=True, help="Staging-only Upstash TCP hostname from its dashboard"
    )
    parser.add_argument("--require-canonical", action="store_true")
    args = parser.parse_args()
    path = args.env_file.resolve()
    if (
        path.name != ".env"
        or not path.is_file()
        or path in {REPO / ".env", REPO / "apps/api/.env"}
        or REPO / ".tmp" not in path.parents
    ):
        print("Use a dedicated .env in a subdirectory of the checkout's ignored .tmp directory.")
        return 2
    try:
        values = {key: value or "" for key, value in dotenv_values(path, interpolate=False).items()}
        names = app_setting_names()
        problems = [
            f"Missing {name}" for name in REQUIRED if not usable_secret(values.get(name, ""))
        ]
        problems += [
            f"Set {name}={expected}"
            for name, expected in EXPLICIT.items()
            if values.get(name) != expected
        ]
        problems += [
            f"Clear inherited setting {name} in this PowerShell process"
            for name in sorted(names.intersection(name.upper() for name in os.environ))
        ]
        if any("${" in value for value in values.values()):
            problems.append(
                "Use literal dotenv values to avoid interpolation from another environment"
            )
        problems += check_targets(values, path.parent, args.redis_host.lower())
        if args.require_canonical and (
            values.get("CLOUDFLARE_R2_CANONICAL_BUCKET") != "pansgpt-staging"
            or not usable_secret(values.get("CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID", ""))
            or not usable_secret(values.get("CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY", ""))
            or values.get("CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID")
            == values.get("CLOUDFLARE_R2_ACCESS_KEY_ID")
        ):
            problems.append("Verify the new staging bucket and its distinct private credential.")
    except (ValueError, OSError, SyntaxError, StopIteration):
        print("Cannot parse the worker configuration or target URLs.")
        return 2
    if problems:
        for problem in problems:
            print(problem)
        return 2
    print("Offline staging configuration checks passed.")
    print(
        "Verify dashboard isolation, certificates, connectivity, migrations and budget before launching."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
