from __future__ import annotations

import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "LearnEasy"
    app_version: str = "2.0.0"
    environment: str = "production"
    debug: bool = False

    host: str = "0.0.0.0"
    port: int = 8000

    # Comma-separated origins, or "*" for open dev access
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"

    # Storage paths
    data_dir: str = str(BACKEND_DIR / "data")
    db_path: str = ""
    upload_dir: str = ""
    max_upload_mb: int = 100

    # Optional LLM provider keys (app works fully offline with deterministic fallback)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Seed sample lectures on fresh DB
    seed_demo_lectures: bool = True

    # Built frontend directory for single-container deployment
    static_dir: str = str(PROJECT_ROOT / "frontend" / "dist")

    def resolved_db_path(self) -> Path:
        return Path(self.db_path) if self.db_path else Path(self.data_dir) / "learneasy.db"

    def resolved_upload_dir(self) -> Path:
        return Path(self.upload_dir) if self.upload_dir else Path(self.data_dir) / "uploads"

    def parsed_cors_origins(self) -> List[str]:
        raw = self.cors_origins.strip()
        if not raw or raw == "*":
            return ["*"]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    def ai_provider_mode(self) -> str:
        if self.gemini_api_key.strip():
            return "gemini"
        if self.openai_api_key.strip():
            return "openai"
        return "local-extractive"


settings = Settings()

# Ensure storage directories exist
os.makedirs(settings.resolved_db_path().parent, exist_ok=True)
os.makedirs(settings.resolved_upload_dir(), exist_ok=True)
