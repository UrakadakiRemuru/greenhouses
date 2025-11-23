import asyncio
import os
import random
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, Depends, Body

from evaluation_emulator.evaluation.auth import authenticate
from evaluation_emulator.evaluation.dtos import MeasurementsPayload

load_dotenv()

app = FastAPI(dependencies=[Depends(authenticate)])


@app.post('/greenhouse-state')
async def greenhouse_state(data: Annotated[MeasurementsPayload, Depends()]):
    '''Возвращает состояние по предоставленным данным.'''
    await asyncio.sleep(5 if os.getenv('DEBUG') else 15 * 60)
    return {'state': random.choice([0, 1, 2])}
