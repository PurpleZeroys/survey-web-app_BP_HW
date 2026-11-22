"""Точка входа приложения."""

from fastapi import FastAPI

from src.api import auth, benchmarks, health, polls, polls_ai
from src.core.config import settings
from src.core.logging_config import setup_logging

setup_logging(debug=settings.DEBUG)

app = FastAPI(
    title="Poll Application",
    description="API для управления опросами",
    version="1.0.0",
)

app.include_router(polls.router)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(polls_ai.router)
app.include_router(benchmarks.router)

# Схема безопасности BearerAuth для Swagger регистрируется в
# src/security/security.py через HTTPBearer(auto_error=False) —
# здесь дополнительные хаки не нужны.
