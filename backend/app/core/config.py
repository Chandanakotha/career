import os
from pathlib import Path
from dotenv import load_dotenv

# Locate the .env file relative to this file's position (app/core/config.py -> backend/.env)
env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

# SECRET_KEY values that must never sign a real token. Any of these in production
# means the signing key is public knowledge and every JWT is forgeable.
INSECURE_SECRET_KEYS = frozenset({
    "",
    "change_this_later",
    "changeme",
    "secret",
    "your-secret-key-here",
})


def _env_flag(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


def _env_list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


def _default_database_url() -> str:
    """SQLite fallback for DATABASE_URL when it is unset outside production.

    ``app.database.session`` builds the engine at import time from this value,
    and ``create_engine("")`` raises ``ArgumentError: Could not parse SQLAlchemy
    URL``. That is exactly what broke CI: the Stage 1-15 verification scripts
    import ``app.database.session`` (constructing the engine) *before* swapping
    in their own in-memory SQLite engine, so with no ``.env`` present and
    ``DATABASE_URL`` unset the import crashed before the swap could happen.

    A local SQLite file is a safe default for development and CI. Production is
    deliberately left empty so ``Settings.validate()`` still fails loudly on a
    missing ``DATABASE_URL`` rather than silently serving traffic from SQLite.
    """
    env = os.getenv("ENVIRONMENT", "development").strip().lower()
    if env == "production":
        return ""
    return "sqlite:///./dev.db"


class Settings:
    # ----- Environment -----
    # "development" | "production". Drives the secret-key guard, SQL echo, CORS
    # defaults and whether OTP codes may be written to the console.
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development").strip().lower()

    DATABASE_URL: str = os.getenv("DATABASE_URL", "") or _default_database_url()
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    # JWT & Security settings
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change_this_later")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

    # ----- Logging -----
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    # Emit one JSON object per line instead of human-readable text. Defaults on in
    # production, where logs are scraped by an aggregator rather than read by eye.
    LOG_JSON: bool = _env_flag("LOG_JSON", "false")
    # Log every SQL statement. Never default this on: it prints full JSON report
    # blobs on every query and is a hard throughput ceiling.
    SQL_ECHO: bool = _env_flag("SQL_ECHO", "false")

    # ----- CORS -----
    # Explicit origin allowlist. A wildcard cannot be combined with credentials,
    # so this must be enumerated for the deployed frontend.
    CORS_ORIGINS: list[str] = _env_list(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )

    # ----- Database pool -----
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "5"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "10"))
    DB_POOL_RECYCLE: int = int(os.getenv("DB_POOL_RECYCLE", "1800"))

    # ----- Rate limiting -----
    RATE_LIMIT_ENABLED: bool = _env_flag("RATE_LIMIT_ENABLED", "true")

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    def validate(self) -> None:
        """Fail fast on configuration that is unsafe to serve real traffic with.

        Called at application startup. This raises rather than warns: booting a
        production app whose tokens are signed with a published default key is
        strictly worse than not booting at all, because it looks healthy while
        every account on it is forgeable.
        """
        if not self.is_production:
            return

        problems: list[str] = []
        if self.SECRET_KEY.strip().lower() in INSECURE_SECRET_KEYS:
            problems.append(
                "SECRET_KEY is unset or still a placeholder. Generate one with: "
                "python -c 'import secrets; print(secrets.token_urlsafe(64))'"
            )
        elif len(self.SECRET_KEY) < 32:
            problems.append("SECRET_KEY is shorter than 32 characters.")

        if not self.DATABASE_URL:
            problems.append("DATABASE_URL is not set.")

        if not self.CORS_ORIGINS:
            problems.append("CORS_ORIGINS is empty; the frontend origin must be listed.")
        if "*" in self.CORS_ORIGINS:
            problems.append("CORS_ORIGINS may not be '*' when credentials are allowed.")

        if self.SQL_ECHO:
            problems.append("SQL_ECHO must be off in production.")

        # No email provider is required: signup is instant (no email verification),
        # password reset uses recovery codes, and cold email is sent from the
        # user's own connected Gmail. The app depends on no mail service.

        if problems:
            raise RuntimeError(
                "Refusing to start in production with an insecure configuration:\n  - "
                + "\n  - ".join(problems)
            )

    # ----- File storage / resume upload settings -----
    # Storage backend: "local" for development, "supabase" for production (future).
    STORAGE_BACKEND: str = os.getenv("STORAGE_BACKEND", "local")
    # Root directory for locally stored uploads (backend/uploads).
    UPLOAD_DIR: str = os.getenv(
        "UPLOAD_DIR",
        str(Path(__file__).resolve().parent.parent.parent / "uploads"),
    )
    # Sub-directory (relative to UPLOAD_DIR) where resume files live.
    RESUME_SUBDIR: str = os.getenv("RESUME_SUBDIR", "resumes")
    # Supabase storage bucket name used when STORAGE_BACKEND == "supabase".
    SUPABASE_STORAGE_BUCKET: str = os.getenv("SUPABASE_STORAGE_BUCKET", "resumes")
    # Maximum allowed upload size in bytes (10 MB).
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", str(10 * 1024 * 1024)))

    # ----- Cold email provider (Stage 12) -----
    # The app no longer requires or ships a mail service: cold email is sent from
    # the user's own connected Gmail, and no other feature sends email. These vars
    # remain only to feed the dormant Resend branch of the cold-email provider
    # abstraction and are optional — leaving them unset selects the dev mock, and
    # the `resend` package is not installed.
    RESEND_API_KEY: str = os.getenv("RESEND_API_KEY", "")
    MAIL_FROM: str = os.getenv("MAIL_FROM", "onboarding@resend.dev")
    _placeholder_keys = {"", "your-resend-api-key-here", "your_resend_api_key_here"}
    EMAIL_PROVIDER: str = os.getenv(
        "EMAIL_PROVIDER",
        "resend" if os.getenv("RESEND_API_KEY", "") not in _placeholder_keys else "dev",
    )

    # ----- Google OAuth / Gmail sending (cold email) -----
    # Cold emails are sent from each user's own connected Gmail account via the
    # Gmail API, never from Resend. These come from a Google Cloud OAuth client.
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    # Backend callback URL; must exactly match an Authorized redirect URI on the
    # Google Cloud OAuth client.
    GOOGLE_OAUTH_REDIRECT_URI: str = os.getenv(
        "GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8000/api/gmail/callback"
    )
    # Where the browser is sent after the OAuth callback finishes (the frontend
    # cold-email/settings page). A ?gmail=connected|error flag is appended.
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
    # Optional dedicated key for encrypting stored OAuth tokens at rest. Falls back
    # to SECRET_KEY. Rotating it invalidates stored tokens (users reconnect Gmail).
    GMAIL_TOKEN_ENCRYPTION_KEY: str = os.getenv("GMAIL_TOKEN_ENCRYPTION_KEY", "")

    @property
    def google_oauth_configured(self) -> bool:
        return bool(self.GOOGLE_CLIENT_ID and self.GOOGLE_CLIENT_SECRET)

settings = Settings()
