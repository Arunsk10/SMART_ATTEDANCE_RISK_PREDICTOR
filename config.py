from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    APP_NAME: str = "Smart Attendance Risk Predictor"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = False

    SECRET_KEY: str = "change-this-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"

    ATTENDANCE_EDIT_WINDOW_DAYS: int = 7
    MIN_ATTENDANCE_PCT: float = 75.00

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/attendance_tracker"
    DATABASE_URL_TEST: str = "sqlite+aiosqlite:///./test.db"

    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:4173,http://127.0.0.1:4173"
    )

    # Optional LLM enhancement for recommendations. Disabled by default:
    # without LLM_ENABLED=true and LLM_API_KEY set, the deterministic
    # rule-based engine is used on its own (no external calls, no secrets).
    LLM_ENABLED: bool = False
    LLM_API_KEY: str | None = None
    LLM_MODEL: str = ""
    LLM_BASE_URL: str = ""
    LLM_TIMEOUT_SECONDS: int = 10

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() == "production"

    def model_post_init(self, _context) -> None:
        if self.is_production:
            if not self.SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "SECRET_KEY must be at least 32 characters in production"
                )
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production")


settings = Settings()