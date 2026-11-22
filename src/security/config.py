"""Обратная совместимость: настройки безопасности переехали в src.core.config.

Этот файл оставлен, чтобы не менять импорты в существующем коде.
Новый код должен импортировать настройки напрямую:
    from src.core.config import settings
"""

from src.core.config import settings

SECRET_KEY: str = settings.SECRET_KEY
ALGORITHM: str = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES: int = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS: int = settings.REFRESH_TOKEN_EXPIRE_DAYS
