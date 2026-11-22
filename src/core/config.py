"""Единая точка конфигурации приложения.

Все переменные окружения читаются здесь (pydantic-settings).
В остальном коде запрещены прямые вызовы os.getenv / load_dotenv —
импортируйте `settings` отсюда. Это гарантирует:
- валидацию типов и падение с понятной ошибкой при старте, а не в рантайме;
- дефолты для локальной разработки;
- автодополнение и проверку типов в IDE.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения, читаемые из окружения / .env."""

    # --- База данных (обязательная) ---
    DATABASE_URL: str  # postgresql+asyncpg://user:password@host:5432/dbname

    # --- Безопасность ---
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- LLM (OpenRouter) ---
    OPENROUTER_API_KEY: str
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    DEFAULT_LLM_MODEL: str = "openrouter/owl-alpha"  # модель по умолчанию

    # --- URL-ы приложения (дефолты — для локальной разработки) ---
    PUBLIC_API_URL: str = "http://localhost:8000"  # внутренние ссылки API
    FRONTEND_URL: str = "http://localhost:5173"  # пользовательские ссылки

    # --- Режим отладки: echo SQL-запросов, подробные логи ---
    DEBUG: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # игнорировать лишние поля из .env
    )


settings = Settings()
