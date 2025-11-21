from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBasicCredentials, HTTPBasic
from sqlalchemy import select
from starlette import status

from app.db.models import User
from app.dependencies.db import db_session_dependency

security = HTTPBasic()

credentials_dependency = Annotated[HTTPBasicCredentials, Depends(security)]


async def authenticate(credentials: credentials_dependency, session: db_session_dependency) -> HTTPBasicCredentials:
    query = select(User).where(User.username == credentials.username)
    result = await session.execute(query)
    user: User | None = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username, user with this name is not found!",
            headers={"WWW-Authenticate": "Basic"},
        )
    if not user.check_password(credentials.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password, check it and try again!",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials
