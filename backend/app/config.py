from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/ecommerce_ai.db"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
    CORS_ORIGIN_REGEX: Optional[str] = None
    ML_MODELS_PATH: str = "../models"
    DATA_PATH: str = "../data"
    GENAI_API_KEY: Optional[str] = None
    GEMINI_MODEL: Optional[str] = None
    GENAI_MODEL: str = "gemini-3.5-flash-lite"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def model_post_init(self, __context) -> None:
        # Render and some PaaS providers supply postgres:// which SQLAlchemy 2.0 rejects
        if self.DATABASE_URL.startswith("postgres://"):
            self.DATABASE_URL = self.DATABASE_URL.replace("postgres://", "postgresql://", 1)

    @property
    def active_gemini_model(self) -> str:
        # Prefer GEMINI_MODEL; fall back to legacy GENAI_MODEL for backward compatibility
        raw = (self.GEMINI_MODEL or self.GENAI_MODEL or "gemini-3.5-flash-lite").strip()
        return raw[len("models/"):] if raw.startswith("models/") else raw

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def resolved_models_path(self) -> Path:
        p = Path(self.ML_MODELS_PATH)
        return p if p.is_absolute() else (BACKEND_DIR / p).resolve()

    @property
    def resolved_data_path(self) -> Path:
        p = Path(self.DATA_PATH)
        return p if p.is_absolute() else (BACKEND_DIR / p).resolve()

@lru_cache()
def get_settings():
    return Settings()
