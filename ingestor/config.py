from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class IngestorSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    log_level: str = "INFO"
    backend_api_url: str = "http://localhost:8000"
    internal_ingest_key: str = "change-me-to-a-strong-random-secret"

    # LLM
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash-lite"
    openai_compat_api_key: str = ""
    openai_compat_base_url: str = ""
    openai_compat_model: str = "gpt-4o-mini"
    llm_provider: str = "gemini"
    llm_max_rpm: int = 14

    # Collector A: JobSpy
    jobspy_enabled: bool = True
    jobspy_interval_minutes: int = 5
    jobspy_results_wanted: int = 25
    jobspy_hours_old: int = 24
    jobspy_max_age_days: int = 5
    jobspy_proxies: str = ""

    # Collector B: ATS
    ats_enabled: bool = True
    ats_poll_interval_minutes: int = 2
    ats_max_age_days: int = 7

    # Collector C: Telethon
    telethon_enabled: bool = False
    telegram_api_id: str = ""
    telegram_api_hash: str = ""
    telegram_session_name: str = "sessions/gethired_listener"
    telegram_channels: str = "@offcampusjobsindia,@fresherjobupdates,@walkindrivesindia"

    # Collector D: IMAP
    imap_enabled: bool = False
    imap_host: str = "imap.gmail.com"
    imap_port: int = 993
    imap_user: str = ""
    imap_app_password: str = ""
    imap_poll_interval_seconds: int = 60

    @property
    def proxy_list(self) -> List[str]:
        return [p.strip() for p in self.jobspy_proxies.split(",") if p.strip()]

    @property
    def channel_list(self) -> List[str]:
        return [c.strip() for c in self.telegram_channels.split(",") if c.strip()]


@lru_cache
def get_settings() -> IngestorSettings:
    return IngestorSettings()
