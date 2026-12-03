# ==============================================================================
# PansGPT 2.0 FastAPI Core Settings & Configuration (Phase 2 & 3)
# Validated with Pydantic v2 BaseSettings
# ==============================================================================

from typing import Literal
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application Mode
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    LOG_FORMAT: Literal["auto", "console", "json"] = "auto"
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    LOG_COLOR: Literal["auto", "always", "never"] = "auto"
    LOCAL_DEV_MODE: bool = False  # [PRELAUNCH FIX]
    ENABLE_AI: bool = True
    ENABLE_QUIZ: bool = False
    ENABLE_GOVERNANCE: bool = False  # Enable after governance migration and integration gates.
    FRONTEND_URL: str = "https://pansgpt.com"
    # Speculative generation spends the same daily allowance as student requests.
    ENABLE_QUIZ_INVENTORY: bool = False
    AI_CAPACITY_ENABLED: bool = True
    AI_CAPACITY_SCOPE: str = "pansgpt"
    CHAT_ACTION_RATE_LIMIT_ENABLED: bool = True
    CHAT_ACTION_LIMITS: dict[Literal["send", "upload", "voice"], int] = Field(
        default_factory=lambda: {"send": 60, "upload": 10, "voice": 10}
    )

    @field_validator("CHAT_ACTION_LIMITS")
    @classmethod
    def validate_chat_action_limits(cls, value: dict[str, int]) -> dict[str, int]:
        if set(value) != {"send", "upload", "voice"} or any(
            type(limit) is not int or limit < 1 for limit in value.values()
        ):
            raise ValueError("All chat actions require positive per-minute limits")
        return value

    # Conservative application ceilings; observed provider headers can lower them.
    AI_PROVIDER_BUDGETS: dict[str, dict[str, int]] = Field(
        default_factory=lambda: {
            "google": {"rpm": 10, "rpd": 1000, "tpm": 15000, "tpd": 500000},
            "groq": {"rpm": 30, "rpd": 1000, "tpm": 8000, "tpd": 200000},
            "openrouter": {"rpm": 10, "rpd": 50, "tpm": 8000, "tpd": 100000},
        }
    )

    @field_validator("AI_PROVIDER_BUDGETS")
    @classmethod
    def validate_provider_budgets(
        cls, value: dict[str, dict[str, int]]
    ) -> dict[str, dict[str, int]]:
        for provider in ("google", "groq", "openrouter"):
            budget = value.get(provider, {})
            if any(
                type(budget.get(key)) is not int or budget[key] <= 0
                for key in ("rpm", "rpd", "tpm", "tpd")
            ):
                raise ValueError("Every provider requires positive rpm, rpd, tpm and tpd budgets")
        return value

    ENABLE_INGESTION: bool = True
    MAX_UPLOAD_MB: int = Field(default=50, ge=1)  # [PRELAUNCH FIX]

    @property  # [PRELAUNCH FIX]
    def local_dev_enabled(self) -> bool:  # [PRELAUNCH FIX]
        return self.ENVIRONMENT == "development" and self.LOCAL_DEV_MODE  # [PRELAUNCH FIX]

    def validate_local_dev_mode(self) -> None:  # [PRELAUNCH FIX]
        if self.LOCAL_DEV_MODE and self.ENVIRONMENT != "development":  # [PRELAUNCH FIX]
            raise ValueError(  # [PRELAUNCH FIX]
                "LOCAL_DEV_MODE is only allowed in local development."  # [PRELAUNCH FIX]
            )  # [PRELAUNCH FIX]

    PROJECT_NAME: str = "PansGPT 2.0 Core Engine"
    API_V1_PREFIX: str = "/api/v1"

    # CORS
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "https://pansgpt.com",
        "https://staging.pansgpt.com",
        "https://app.pansgpt.com",
        "https://pansgpt-web.vercel.app",
    ]

    # Database (Supabase PostgreSQL Session/Transaction Pooler)
    DATABASE_URL: str | None = Field(
        default=None,
        description="PostgreSQL Connection URL",
    )
    DATABASE_CA_PEM_BASE64: str | None = None

    # Supabase Gateway & Authentication
    SUPABASE_URL: str | None = Field(
        default=None,
        description="Supabase Project API Gateway URL",
    )
    SUPABASE_ANON_KEY: str | None = Field(default=None, description="Supabase Anonymous Public Key")
    SUPABASE_SERVICE_ROLE_KEY: str | None = Field(
        default=None, description="Supabase Service Role Secret Key"
    )
    SUPABASE_JWT_SECRET: str | None = Field(
        default=None, description="Supabase JWT Verification Secret"
    )
    JWKS_CACHE_TTL_SECONDS: int = 3600
    ROLE_CACHE_TTL_SECONDS: int = 300

    # Cloudflare R2 Document Storage (S3-Compatible)
    CLOUDFLARE_R2_ACCESS_KEY_ID: str | None = None
    CLOUDFLARE_R2_SECRET_ACCESS_KEY: str | None = None
    CLOUDFLARE_R2_ENDPOINT: str | None = None
    CLOUDFLARE_R2_BUCKET_STAGING: str = "pansgpt-library-staging"
    CLOUDFLARE_R2_BUCKET_PRODUCTION: str = "pansgpt-library-production"
    CLOUDFLARE_R2_CANONICAL_BUCKET: Literal["pansgpt-staging", "pansgpt-production"] | None = None
    CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID: str | None = None
    CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY: str | None = None

    # Keep the separate production deployment compatible with its existing inputs.
    CLOUDFLARE_R2_ACCOUNT_ID: str | None = None
    R2_ACCOUNT_ID: str | None = None
    R2_ACCESS_KEY_ID: str | None = None
    R2_SECRET_ACCESS_KEY: str | None = None

    @field_validator("CLOUDFLARE_R2_CANONICAL_BUCKET", mode="before")
    @classmethod
    def normalize_optional_canonical_bucket(cls, value: str | None) -> str | None:
        return value or None

    # LibreOffice Office to PDF Conversion Path  # [OFFICE PDF FIX]
    SOFFICE_PATH: str = ""  # [OFFICE PDF FIX]

    @property
    def r2_bucket_name(self) -> str:
        if self.ENVIRONMENT == "production":
            return self.CLOUDFLARE_R2_BUCKET_PRODUCTION
        return self.CLOUDFLARE_R2_BUCKET_STAGING

    @property
    def r2_canonical_bucket(self) -> str | None:
        bucket = self.CLOUDFLARE_R2_CANONICAL_BUCKET
        if bucket is not None:
            expected = (
                "pansgpt-production" if self.ENVIRONMENT == "production" else "pansgpt-staging"
            )
            if bucket != expected:
                raise ValueError("Canonical R2 bucket must match the configured environment.")
            if not (
                self.CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID
                and self.CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY
            ):
                raise ValueError("A separate canonical R2 credential is required.")
            if (
                self.CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID == self.r2_access_key
                or self.CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY == self.r2_secret_key
            ):
                raise ValueError("Canonical storage requires a bucket-scoped credential.")
        return bucket

    @property
    def r2_access_key(self) -> str | None:
        return self.CLOUDFLARE_R2_ACCESS_KEY_ID or (
            self.R2_ACCESS_KEY_ID if self.ENVIRONMENT == "production" else None
        )

    @property
    def r2_secret_key(self) -> str | None:
        return self.CLOUDFLARE_R2_SECRET_ACCESS_KEY or (
            self.R2_SECRET_ACCESS_KEY if self.ENVIRONMENT == "production" else None
        )

    @property
    def r2_endpoint_url(self) -> str | None:
        if self.CLOUDFLARE_R2_ENDPOINT:
            return self.CLOUDFLARE_R2_ENDPOINT
        if self.ENVIRONMENT == "production":
            account_id = self.CLOUDFLARE_R2_ACCOUNT_ID or self.R2_ACCOUNT_ID
            if account_id:
                return f"https://{account_id}.r2.cloudflarestorage.com"
        return None

    # Client Application Secret Headers (x-api-key)
    X_API_KEY_WEB: str | None = None
    X_API_KEY_MOBILE: str | None = None
    X_API_KEY_DESKTOP: str | None = None

    # AI / LLM Providers ($0 Budget Tier) - Strictly Gemma for generation, Gemini only for 1536d embedding  # [DIM 1536]
    GEMINI_API_KEY: str | None = None
    # Legacy setting retained for environment compatibility; Google no longer requires ZDR.
    GOOGLE_ZDR_CONFIRMED: bool = False
    GROQ_ZDR_CONFIRMED: bool = False
    OPENAI_ZDR_CONFIRMED: bool = False
    OPENROUTER_ZDR_CONFIRMED: bool = False
    TAVILY_ZDR_CONFIRMED: bool = False
    # Public-query exception approved locally on 25 October; never claim verified ZDR.
    TAVILY_PUBLIC_SEARCH_ALLOWED: bool = False
    COHERE_ZDR_CONFIRMED: bool = False

    def provider_privacy_allowed(self, provider: str) -> bool:
        """Google has a user-approved retention exception; other providers require ZDR."""
        verified = {
            "google": True,
            "groq": self.GROQ_ZDR_CONFIRMED,
            "openai": self.OPENAI_ZDR_CONFIRMED,
            "openrouter": self.OPENROUTER_ZDR_CONFIRMED,
            "tavily": self.TAVILY_ZDR_CONFIRMED,
            "cohere": self.COHERE_ZDR_CONFIRMED,
        }
        return verified.get(provider, False)

    def require_provider_privacy(self, provider: str) -> None:
        """Enforce the provider policy without representing Google's exception as ZDR."""
        if not self.provider_privacy_allowed(provider):
            raise RuntimeError(f"Provider {provider} is blocked: ZDR has not been verified.")

    GEMINI_PRIMARY_MODEL: str = "gemma-4-31b-it"
    GEMINI_SECONDARY_MODEL: str = "gemma-4-26b-a4b-it"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-2"  # 1536d, Google AI Studio  # [DIM 1536]
    GEMINI_EMBEDDING_DIMENSIONS: int = 1536  # [DIM 1536]
    HYDE_GENERATION_MODEL: str = (
        "gemma-4-31b-it"  # Model used for HyDE passage generation during RAG
    )
    EMBEDDER_FAKE_MODE: bool = False  # [EMBED FIX]
    VISION_FAKE_MODE: bool = False  # [IMAGE FIX]

    GROQ_API_KEY: str | None = None
    # Keep the existing environment variable name for deployed settings.
    GROQ_FALLBACK_MODEL: str = "openai/gpt-oss-120b"
    GROQ_SECONDARY_MODEL: str = "qwen/qwen3.8-27b"
    GROQ_EXPANSION_MODEL: str = "qwen/qwen3.8-27b"
    WHISPER_PRIMARY_MODEL: str = "whisper-large-v3-turbo"
    WHISPER_SECONDARY_MODEL: str = "whisper-large-v3"
    OPENAI_API_KEY: str | None = None
    WHISPER_FALLBACK_MODEL: str = "whisper-1"
    WHISPER_MAX_FILE_SIZE_BYTES: int = 25 * 1024 * 1024
    WHISPER_ALLOWED_MIME_TYPES: list[str] = [
        "audio/webm",
        "audio/mp4",
        "audio/m4a",
        "audio/x-m4a",
        "audio/wav",
        "audio/x-wav",
        "audio/wave",
        "audio/mpeg",
        "audio/mp3",
        "audio/ogg",
        "audio/opus",
        "video/webm",
    ]
    WHISPER_PHARMACY_PROMPT: str = (
        "Pharmacy, pharmacology, pharmacokinetics, pharmacodynamics, dosage, bioavailability, "
        "posology, contraindications, adverse drug reactions, monograph, clinical biochemistry, "
        "pathophysiology, medicinal chemistry, therapeutics, BNF, haloperidol, ciprofloxacin, "
        "metformin, gentamicin, hydrochlorothiazide, amlodipine, salbutamol, omeprazole."
    )

    OPENROUTER_API_KEY: str | None = None
    OPENROUTER_FALLBACK_MODEL: str = "nvidia/nemotron-3-ultra-550b-a55b:free"
    OPENROUTER_FAST_MODEL: str = "nvidia/nemotron-3-super-120b-a12b:free"

    # Purpose-Driven Token Ceilings (Section 6.5.3)
    TEXT_CHAT_MAX_TOKENS: int = 4096
    CHAT_FIRST_CHUNK_TIMEOUT_S: float = Field(default=25, gt=0)  # [CHAT FIX]
    CHAT_TEXT_START_TIMEOUT_S: float = Field(default=10, gt=0, le=25)
    CHAT_CHUNK_GAP_TIMEOUT_S: float = Field(default=30, gt=0)  # [CHAT FIX]
    CHAT_TOTAL_TIMEOUT_S: float = Field(default=120, gt=0)  # [CHAT FIX]
    INTENT_ROUTER_TOTAL_TIMEOUT_S: float = Field(default=24, gt=0, le=30)
    INTENT_ROUTER_ATTEMPT_TIMEOUT_S: float = Field(default=8, gt=0, le=15)
    INTENT_ROUTER_MAX_TOKENS: int = Field(default=768, ge=128, le=2048)
    CHAT_RETRIEVAL_TIMEOUT_S: float = Field(default=25, gt=0, le=60)
    HYDE_TIMEOUT_S: float = Field(default=8, gt=0)  # [CHAT FIX]
    VISION_REPLY_MAX_TOKENS: int = 2048
    VISION_EXTRACTION_MAX_TOKENS: int = 768

    # Query Expansion & HyDE Configuration (Section 6B.6)
    ENABLE_QUERY_EXPANSION: bool = True
    QUERY_EXPANSION_GROQ_TIMEOUT_SECONDS: float = 5.0
    QUERY_EXPANSION_HYDE_TIMEOUT_SECONDS: float = 10.0
    QUERY_EXPANSION_TIMEOUT_SECONDS: float = 5.0
    HYDE_TIMEOUT_SECONDS: float = 10.0

    # Re-ranking Engine Configuration (Section 6B.7)
    RERANKER_PROVIDER: Literal["flashrank", "cohere", "heuristic"] = "flashrank"
    RERANKER_MODEL: str = "ms-marco-TinyBERT-L-2-v2"
    RERANKER_CACHE_DIR: str | None = None
    COHERE_API_KEY: str | None = None
    COHERE_RERANK_MODEL: str = "rerank-v3.5"
    RERANKER_TIMEOUT_SECONDS: float = 0.30
    RERANKER_MIN_SCORE_THRESHOLD: float = 0.38
    RERANKER_DEFAULT_TOP_K: int = 6

    # Multimodal Vision Settings (Roadmap 6B.14 & Section 7)
    GEMINI_VISION_MODEL: str = "gemma-4-26b-a4b-it"  # [VISION FIX]
    OPENROUTER_VISION_MODEL: str = "nvidia/nemotron-nano-12b-v2-vl:free"
    GROQ_VISION_MODEL: str = "qwen/qwen3.8-27b"
    VISION_MAX_OUTPUT_TOKENS: int = 1024  # [PHASE2 FIX]
    # Conservative admission estimate; actual provider usage reconciles it.
    VISION_INPUT_TOKEN_RESERVE: int = Field(default=4096, ge=1)
    VISION_MAX_FILE_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB maximum payload
    VISION_PER_TIER_TIMEOUT_SECONDS: float = 10.0  # 10s per provider tier
    VISION_OVERALL_TIMEOUT_SECONDS: float = 25.0  # 25s global pipeline timeout

    # Web Search Quotas & Caching (Roadmap 6B.13 & Section 8)
    WEB_SEARCH_ENABLED: bool = True  # [CHAT FIX 2]
    WEB_SEARCH_DAILY_LIMIT_STUDENT: int = 5
    WEB_SEARCH_DAILY_LIMIT_PRO: int = 25
    WEB_SEARCH_DAILY_LIMIT_STAFF: int = 50
    WEB_SEARCH_CACHE_TTL_SECONDS: int = 3600  # 1 hour TTL
    WEB_SEARCH_TIMEOUT_SECONDS: float = 8.0
    WEB_SEARCH_CURRENT_CACHE_TTL_SECONDS: int = Field(default=120, ge=0, le=300)
    AI_REQUEST_TIMEZONE: str = "Africa/Lagos"

    @field_validator("AI_REQUEST_TIMEZONE")
    @classmethod
    def validate_request_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("Use a valid IANA timezone for AI request dates.") from exc
        return value

    # Search Tool Integration
    TAVILY_API_KEY: str | None = None

    # Cache & Background Workers (Upstash Redis)
    REDIS_URL: str | None = None
    UPSTASH_REDIS_URL: str | None = None  # Existing production input.

    @property
    def redis_connection_url(self) -> str | None:
        if self.ENVIRONMENT == "production":
            return self.UPSTASH_REDIS_URL or self.REDIS_URL
        return self.REDIS_URL

    # Transactional Email (Resend)
    RESEND_API_KEY: str | None = None
    EMAIL_FROM: str = "PansGPT <support@pansgpt.com>"

    # Payments (Paystack & Flutterwave)
    PAYSTACK_SECRET_KEY: str | None = None
    PAYSTACK_WEBHOOK_SECRET: str | None = None
    FLUTTERWAVE_SECRET_KEY: str | None = None
    FLUTTERWAVE_WEBHOOK_SECRET: str | None = None

    # Observability
    SENTRY_DSN: str | None = None

    @field_validator("GEMINI_EMBEDDING_MODEL", mode="before")
    @classmethod
    def normalize_gemini_embedding_model(cls, v: str | None) -> str:
        if not v or v in (
            "gemini-embedding-002",
            "models/gemini-embedding-002",
            "gemini-embedding-exp-03-07",
            "models/gemini-embedding-exp-03-07",
        ):
            return "gemini-embedding-2"
        return v

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: list[str] | str) -> list[str] | str:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    @model_validator(mode="after")
    def validate_environment_requirements(self) -> "Settings":
        """Fail-fast validation enforcing mandatory secrets on staging and production."""
        self.validate_local_dev_mode()  # [PRELAUNCH FIX]
        canonical_bucket = self.r2_canonical_bucket
        legacy_bucket = self.r2_bucket_name
        if self.ENVIRONMENT != "production" and legacy_bucket in {
            self.CLOUDFLARE_R2_BUCKET_PRODUCTION,
            "pansgpt-library-production",
            "pansgpt-production",
        }:
            raise ValueError("Development and staging cannot select a production R2 bucket.")
        if canonical_bucket == legacy_bucket:
            raise ValueError("Canonical R2 storage requires a distinct bucket.")
        if (
            self.ENVIRONMENT != "production"
            and not canonical_bucket
            and (
                self.CLOUDFLARE_R2_CANONICAL_ACCESS_KEY_ID
                or self.CLOUDFLARE_R2_CANONICAL_SECRET_ACCESS_KEY
            )
        ):
            raise ValueError("Canonical R2 credentials require a canonical bucket name.")
        if canonical_bucket and self.ENVIRONMENT != "production":
            if self.LOCAL_DEV_MODE or legacy_bucket != "pansgpt-library-staging":
                raise ValueError(
                    "Shared staging storage requires real auth and the legacy staging bucket."
                )
            endpoint = urlsplit(self.r2_endpoint_url or "")
            if (
                endpoint.scheme != "https"
                or not (endpoint.hostname or "").endswith(".r2.cloudflarestorage.com")
                or endpoint.username is not None
                or endpoint.port not in {None, 443}
                or endpoint.path not in {"", "/"}
                or endpoint.query
                or endpoint.fragment
                or not self.r2_access_key
                or not self.r2_secret_key
            ):
                raise ValueError(
                    "The staging R2 buckets require a private S3 endpoint and both credentials."
                )
        if self.ENVIRONMENT in ("staging", "production"):
            missing = []
            for field_name in (
                "DATABASE_URL",
                "SUPABASE_URL",
                "SUPABASE_ANON_KEY",
                "SUPABASE_SERVICE_ROLE_KEY",
            ):
                val = getattr(self, field_name)
                if not val or "placeholder" in str(val).lower() or "example" in str(val).lower():
                    missing.append(field_name)
            if self.EMBEDDER_FAKE_MODE or self.VISION_FAKE_MODE:
                raise ValueError("Fake engines are forbidden in hosted environments")
            if self.ENABLE_AI and not any(
                (self.GEMINI_API_KEY, self.GROQ_API_KEY, self.OPENROUTER_API_KEY)
            ):
                missing.append("AI provider credential")
            if self.ENABLE_INGESTION:
                if self.ENVIRONMENT == "staging" and not canonical_bucket:
                    missing.append("CLOUDFLARE_R2_CANONICAL_BUCKET")
                for name, value in (
                    ("GEMINI_API_KEY", self.GEMINI_API_KEY),
                    ("CLOUDFLARE_R2_ENDPOINT", self.r2_endpoint_url),
                    ("CLOUDFLARE_R2_ACCESS_KEY_ID", self.r2_access_key),
                    ("CLOUDFLARE_R2_SECRET_ACCESS_KEY", self.r2_secret_key),
                    ("REDIS_URL", self.redis_connection_url),
                ):
                    if not value or any(
                        marker in str(value).lower()
                        for marker in ("placeholder", "your-", "your_", "dummy", "example")
                    ):
                        missing.append(name)
            if self.OPENROUTER_API_KEY and not self.OPENROUTER_FALLBACK_MODEL.endswith(":free"):
                raise ValueError("The zero-budget OpenRouter fallback must use a :free model")
            if self.OPENROUTER_API_KEY and not self.OPENROUTER_FAST_MODEL.endswith(":free"):
                raise ValueError("The zero-budget OpenRouter secondary must use a :free model")
            if missing:
                raise ValueError(
                    f"CRITICAL: Missing or invalid required environment variables for {self.ENVIRONMENT}: {', '.join(missing)}"
                )
        elif self.ENVIRONMENT == "development" and not self.DATABASE_URL:
            # Safe default to local Docker Postgres if none provided in development
            object.__setattr__(
                self,
                "DATABASE_URL",
                "postgresql://postgres:postgres@127.0.0.1:54322/postgres",
            )
        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
        hide_input_in_errors=True,
    )


settings = Settings()
