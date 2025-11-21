import datetime
import uuid
from typing import Annotated

from fastapi import APIRouter, Path, Depends
from fastapi.params import Query

from app.dependencies import db_session_dependency
from .dtos import GreenhouseStatistics, GreenhouseFilterParams
from .queries import get_greenhouse_statistics
from .utils import (get_time, get_internal_status, prepare_statistics)

router = APIRouter(prefix='/greenhouses', tags=['greenhouses'], responses={404: {'description': 'Not found'}})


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
