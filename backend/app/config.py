from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "sqlite+aiosqlite:///./gethired.db"
    redis_url: str = "redis://localhost:6379/0"

    # Security
    internal_ingest_key: str = "change-me-to-a-strong-random-secret"
    api_access_token: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # User Profile (used in referral drafts & X-Ray)
    user_full_name: str = "Akshit Sharma"
    user_college_name: str = "NIT Trichy"
    user_graduation_year: str = "2027"
    user_skills: str = "Java,Spring Boot,Python,SQL,PostgreSQL,HTML,CSS,Bootstrap,REST API,Full Stack"
    user_resume_url: str = "https://drive.google.com/file/d/your-resume-id/view"
    priority_companies: str = (
        "razorpay,groww,postman,browserstack,atlassian,nvidia,cisco,stripe,"
        "databricks,cloudflare,freshworks,paytm,zoho,tcs,infosys,wipro,cognizant,accenture"
    )

    @property
    def priority_company_set(self) -> set[str]:
        return {c.strip().lower() for c in self.priority_companies.split(",") if c.strip()}

    # AI / Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash-lite"
    openai_compat_api_key: str = ""
    openai_compat_base_url: str = ""
    openai_compat_model: str = "gpt-4o-mini"
    llm_provider: str = "gemini"

    # Notifications
    firebase_credentials_path: str = "./firebase-service-account.json"
    telegram_bot_token: str = ""
    telegram_alert_chat_id: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def user_skill_list(self) -> List[str]:
        return [s.strip() for s in self.user_skills.split(",") if s.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
