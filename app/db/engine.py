from sqlalchemy.ext.asyncio import create_async_engine

from app.core import settings

engine = create_async_engine(
    settings.DB_URL,
    echo=settings.ENGINE_ECHO,
)
