"""Подключение к базе данных (асинхронное).

Настройки берутся из единого конфига src.core.config,
прямое чтение переменных окружения здесь не используется.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import settings

# Для async SQLAlchemy URL должен использовать асинхронный драйвер:
# PostgreSQL: postgresql+asyncpg://user:password@host/dbname
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,  # автоматически переподключит базу, если она "уснула"
    echo=settings.DEBUG,  # SQL-логи только в режиме отладки
    connect_args={"server_settings": {"timezone": "Europe/Moscow"}},
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Асинхронная зависимость FastAPI: выдаёт сессию БД на время запроса."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()  # откат при ошибке в эндпоинте
            raise
