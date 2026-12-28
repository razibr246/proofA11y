from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "ProofA11y"
    secret_key: str = secrets.token_urlsafe(32)
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    database_url: str = f"sqlite+aiosqlite:///{ROOT_DIR / 'proofa11y_dev.db'}"
    redis_url: str = "redis://localhost:6379/0"
    use_inline_worker: bool = True

    demo_targets_base_url: str = "http://127.0.0.1:8000/demo-targets"

    # AI / LLM providers (strictly server-side)
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    google_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    max_agent_steps: int = 12
    max_scan_llm_budget_usd: float = 0.25
    emergency_kill_switch: bool = False

    # GitHub App
    github_app_id: str = ""
    github_app_private_key: str = ""
    github_client_id: str = ""
    github_client_secret: str = ""

    # Storage
    local_storage_dir: str = str(ROOT_DIR / "storage")
    r2_endpoint_url: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket_name: str = "proofa11y-evidence"

    # Auth cookies
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    # Permanent honest coverage disclosure
    automated_coverage_note: str = (
        "Automated testing detects roughly 30%–57% of WCAG issues by volume "
        "(static rule floor), supplemented by ProofA11y's dynamic keyboard, "
        "focus-occlusion, 320px reflow, and overlay-script runtime probes. "
        "Automated verification never reaches 100%; pair this report with the "
        "included guided manual screen-reader checklist. ProofA11y does not "
        "claim 100% WCAG or ADA compliance."
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
