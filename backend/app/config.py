"""SalesPilot configuration — loaded from environment via pydantic-settings.

All secrets live in .env (never committed). See .env.example for every key.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings. Every field maps to an env var (case-insensitive)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Database ────────────────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://salespilot:changeme@postgres:5432/salespilot"
    postgres_user: str = "salespilot"
    postgres_password: str = "changeme"
    postgres_db: str = "salespilot"

    # ── Redis (short-term memory) ───────────────────────────────────────
    redis_url: str = "redis://redis:6379/0"

    # ── Auth ────────────────────────────────────────────────────────────
    admin_username: str = "admin"
    admin_password: str = "changeme"

    # ── LLM ─────────────────────────────────────────────────────────────
    openai_api_key: str = ""

    # ── Search ──────────────────────────────────────────────────────────
    tavily_api_key: str = ""
    serper_api_key: str = ""

    # ── Email ───────────────────────────────────────────────────────────
    resend_api_key: str = ""
    email_from: str = "sales@yourdomain.com"
    email_dry_run: bool = True

    # ── Contact Enrichment ──────────────────────────────────────────────
    apollo_api_key: str = ""
    hunter_api_key: str = ""

    # ── Calendar / Meetings ─────────────────────────────────────────────
    google_calendar_credentials: str = ""
    calendly_link: str = ""

    # ── WhatsApp (extra credit) ─────────────────────────────────────────
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = "whatsapp:+14155238886"
    sdr_whatsapp_number: str = "+10000000000"  # SDR's phone to receive alerts

    # ── Safety Caps ─────────────────────────────────────────────────────
    deep_research_max_per_run: int = 20
    outreach_max_per_run: int = 50

    # ── App ─────────────────────────────────────────────────────────────
    log_level: str = "INFO"
    dry_run: bool = True

    @property
    def is_demo_mode(self) -> bool:
        """True when no real LLM key is configured — triggers mock adapters."""
        return (
            not self.openai_api_key
            or self.openai_api_key.startswith("sk-...")
            or self.dry_run
        )


settings = Settings()
