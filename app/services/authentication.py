from fastapi import HTTPException, status
from fastapi.security import HTTPBasicCredentials
from sqlalchemy import select

from app.dependencies import credentials_dependency, db_session_dependency
from app.db.models import User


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