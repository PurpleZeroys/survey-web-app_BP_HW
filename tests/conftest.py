"""Общие фикстуры тестов.

Переменные окружения выставляются ДО импорта приложения,
иначе pydantic-settings упадёт на обязательных полях.
"""

import os

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("OPENROUTER_API_KEY", "test-openrouter-key")
