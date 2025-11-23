import datetime
import uuid
from http.client import HTTPException
from typing import Annotated

from fastapi import APIRouter, Depends, Path, status, BackgroundTasks
from fastapi.params import Query
from fastapi.security import HTTPBasicCredentials
from sqlalchemy import select

from app.db.models import Greenhouse
from app.dependencies import db_session_dependency, authenticate
from .background_tasks import process_data
from .dtos import GreenhouseStatistics, GreenhouseFilterParams, RefreshGreenhouseBody
from .queries import get_greenhouse_statistics
from .utils import (get_time, get_internal_status, prepare_statistics)

router = APIRouter(prefix='/greenhouses', tags=['greenhouses'],
                   responses={status.HTTP_404_NOT_FOUND: {'description': 'Not found'}})


@router.get('/', response_model=list[GreenhouseStatistics])
async def greenhouses(
        session: db_session_dependency,
        filter_params: Annotated[GreenhouseFilterParams, Depends()],
        dt_from: Annotated[datetime.datetime | None, Query(
            title="Время начала анализа",
            description="Дата и время начала анализа теплиц.",
        )] = None,
        dt_to: Annotated[datetime.datetime | None, Query(
            title="Время конца анализа",
            description="Дата и время конца анализа теплиц.",
        )] = None,
):
    '''
    Информация о средних показателях и текущем состоянии теплиц.
    '''
    dt_from, dt_to = get_time(dt_from, dt_to)
    status = get_internal_status(filter_params.status)
    statistic_generator = await get_greenhouse_statistics(session, dt_from, dt_to, filter_params.region_name,
                                                          filter_params.greenhouse_name, status,
                                                          filter_params.ordering_field, filter_params.order_by_desc)
    return prepare_statistics(statistic_generator)


@router.post('/{greenhouse_id}/refresh', responses={status.HTTP_202_ACCEPTED: {'detail': 'Refreshing..'}})
async def refresh(
        session: db_session_dependency,
        background_tasks: BackgroundTasks,
        credentials: Annotated[HTTPBasicCredentials, Depends(authenticate)],
        greenhouse_id: Annotated[uuid.UUID, Path(title='Идентификационный номер теплицы.')],
        dates: RefreshGreenhouseBody | None,
):
    '''
    Запрашивает данные по всем метрикам выбранной теплицы и записывает их в бд.
    Тело запроса принимает даты и время для обновления данных. По умолчанию происходит обновление данных с момента
    последней синхронизации, если таковая была, иначе за последние 24 часа.
    '''
    if dates is None or not dates:
        dates = RefreshGreenhouseBody()

    if dates.dt_from is None and dates.dt_to is None:
        dates.dt_to = datetime.datetime.now(datetime.UTC)
        result = await session.execute(
            select(Greenhouse.id, Greenhouse.last_sync).where(Greenhouse.id == greenhouse_id)
        )
        greenhouse_mapping = result.mappings().one()
        if not greenhouse_mapping.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                                detail=f'Greenhouse with id {greenhouse_id} does not exist.')
        dates.dt_from = greenhouse_mapping.last_sync or dates.dt_to - datetime.timedelta(hours=24)

    background_tasks.add_task(process_data, credentials, greenhouse_id, dates)
