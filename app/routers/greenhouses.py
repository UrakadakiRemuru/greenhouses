import datetime
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Path, status, BackgroundTasks
from fastapi.params import Query
from fastapi.security import HTTPBasicCredentials

from app.dependencies import db_session_dependency, authenticate
from .background_tasks import process_data, evaluate_data
from .dtos import (GreenhouseStatistics, GreenhouseFilterParams, RefreshGreenhouseBody, MeasurementResponse,
                   MeasurementsFilterParams, MeasurementUpdateRequest, StatusHistoryFilter,
                   GreenhouseStatusHistoryResponse)
from .queries import (get_greenhouse_statistics, get_greenhouse_information, get_measurements, get_measurement,
                      update_measurement_data, get_status_history)
from .utils import (get_time, get_internal_status, prepare_statistics, prepare_measurement_update_data)

router = APIRouter(prefix='/greenhouses', tags=['greenhouses'],
                   responses={status.HTTP_404_NOT_FOUND: {'description': 'Not found'}})

greenhouse_id_path = Annotated[uuid.UUID, Path(title='Идентификационный номер теплицы.')]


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
    Информация о средних показателях и текущем состоянии теплиц. По умолчанию возвращает показатели за последние 24 часа.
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
        greenhouse_id: greenhouse_id_path,
        dates: RefreshGreenhouseBody | None,
):
    '''
    Запрашивает данные по всем метрикам выбранной теплицы и записывает их в бд.
    Тело запроса принимает даты и время для обновления данных. По умолчанию происходит обновление данных с момента
    последней синхронизации, если таковая была, иначе за последние 24 часа.
    '''
    greenhouse_mapping = await get_greenhouse_information(session, greenhouse_id)

    if dates is None or not dates:
        dates = RefreshGreenhouseBody()

    if dates.dt_from is None and dates.dt_to is None:
        dates.dt_to = datetime.datetime.now(datetime.UTC)
        dates.dt_from = greenhouse_mapping.last_sync or dates.dt_to - datetime.timedelta(hours=24)

    background_tasks.add_task(process_data, credentials, greenhouse_id, dates)


@router.get('/{greenhouse_id}/measurements', response_model=list[MeasurementResponse])
async def measurements(
        session: db_session_dependency,
        greenhouse_id: greenhouse_id_path,
        dates: Annotated[RefreshGreenhouseBody, Depends()],
        filter_params: Annotated[MeasurementsFilterParams, Depends()]
):
    '''
    Предоставляет информацию о метриках выбранной теплицы. По умолчанию возвращает измерения за последние 24 часа с
    последнего времени синхронизации данных (получения данных от сервиса "Теплицы").
    '''
    greenhouse_mapping = await get_greenhouse_information(session, greenhouse_id)

    if dates is None or not dates:
        dates = RefreshGreenhouseBody()

    if dates.dt_from is None and dates.dt_to is None:
        dates.dt_to = greenhouse_mapping.last_sync or datetime.datetime.now(datetime.UTC)
        dates.dt_from = dates.dt_to - datetime.timedelta(hours=24)

    return await get_measurements(session, greenhouse_id, dates, filter_params)


@router.put('/{greenhouse_id}/measurements/{measurement_id}', response_model=MeasurementResponse)
async def update_measurement(
        session: db_session_dependency,
        measurement_id: Annotated[int, Path(title='Идентификационный номер измерения')],
        update_data: MeasurementUpdateRequest
):
    '''Позволяет обновить данные выбранного измерения, а именно значение и причину изменения.'''
    measurement = await get_measurement(session, measurement_id)
    data = prepare_measurement_update_data(update_data)
    return await update_measurement_data(session, measurement.id, data)


@router.get('/{greenhouse_id}/status-history', response_model=list[GreenhouseStatusHistoryResponse])
async def status_history(
        session: db_session_dependency,
        greenhouse_id: greenhouse_id_path,
        filter_params: Annotated[StatusHistoryFilter, Depends()],
        dates: Annotated[RefreshGreenhouseBody, Depends()],
):
    '''
    Предоставляет историю статусов выбранной теплицы за указанный промежуток времени.
    По умолчанию за последние 24 часа.
    '''

    greenhouse_mapping = await get_greenhouse_information(session, greenhouse_id)

    if dates is None or not dates:
        dates = RefreshGreenhouseBody()

    if dates.dt_from is None and dates.dt_to is None:
        dates.dt_to = datetime.datetime.now(datetime.UTC)
        dates.dt_from = dates.dt_to - datetime.timedelta(hours=24)

    return await get_status_history(session, greenhouse_mapping.id, dates, filter_params)


@router.post('/{greenhouse_id}/reevaluate', responses={status.HTTP_202_ACCEPTED: {'detail': f'Reevaluating..'}})
async def reevaluate(
        session: db_session_dependency,
        greenhouse_id: greenhouse_id_path,
        credentials: Annotated[HTTPBasicCredentials, Depends(authenticate)],
        background_tasks: BackgroundTasks,
        dates: RefreshGreenhouseBody | None = None,
):
    '''
    Запускает обращение к сервису "Оценка" и обновляет статус теплицы по данным в заданный период времени.
    По умолчанию оцениваются данные за месяц последний до даты последнего оценивания, если таковая имеется,
    иначе за месяц до даты текущего обращения.
    '''
    greenhouse_mapping = await get_greenhouse_information(session, greenhouse_id)

    if dates is None or not dates:
        dates = RefreshGreenhouseBody()

    if dates.dt_from is None and dates.dt_to is None:
        dates.dt_to = greenhouse_mapping.last_evaluation or datetime.datetime.now(datetime.UTC)
        dates.dt_from = dates.dt_to - datetime.timedelta(days=30)

    background_tasks.add_task(evaluate_data, credentials, greenhouse_id, dates)
