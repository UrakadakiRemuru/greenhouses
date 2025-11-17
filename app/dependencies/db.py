from typing import AsyncGenerator, Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session

async def get_session() -> AsyncGenerator:
    async with async_session() as session:
        yield session

db_session_dependency = Annotated[AsyncSession, Depends(get_session)]