import logging
from typing import Annotated

from fastapi import FastAPI, Depends
from fastapi.security import HTTPBasicCredentials

from app.dependencies import authenticate
from app.core.settings import setup_logging
from app.core.tasks import test_task
from app.routers import greenhouses
setup_logging()

app = FastAPI(title="Greenhouse Control API", dependencies=[Depends(authenticate)])

app.include_router(greenhouses.router)

@app.get("/")
async def root(credential: Annotated[HTTPBasicCredentials, Depends(authenticate)]):
    logging.getLogger("communication").info(
        f'Пользователь {credential.username} авторизован с паролем {credential.password}!')
    test_task.delay()
    return {"message": "Greenhouse Control API is running"}
