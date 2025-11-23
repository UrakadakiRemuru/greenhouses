import datetime
import uuid
from typing import Generator, NamedTuple, Sequence

from fastapi import HTTPException, status
from sqlalchemy import select, func, and_, case, RowMapping, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db.models import (
    Measurement,
    Greenhouse,
    Region,
    GreenhouseStatusHistory,
)
from app.db.utils import GreenhouseStatus, MetricType
from .dtos import RefreshGreenhouseBody, MeasurementsFilterParams, StatusHistoryFilter
from .utils import MeasurementUpdateDict


async def get_greenhouse_statistics(
        session: AsyncSession,
        dt_from: datetime.datetime,
        dt_to: datetime.datetime,
        region_name: str | None = None,
        greenhouse_name: str | None = None,
        status: str | None = None,
        ordering_field: str | None = None,
        ordered_by_desc: bool = False,
) -> Generator[RowMapping, None, None]:
    '''
    Возвращает агрегированные метрики теплиц:
    - greenhouse.id, greenhouse.name
    - region.id, region.name
    - metric_type, mean, stddev
    - status, last_evaluation, last_sync
    '''

    last_status_sub = (
        select(
            GreenhouseStatusHistory.greenhouse_id,
            GreenhouseStatusHistory.status,
            GreenhouseStatusHistory.ts,
        )
        .distinct(GreenhouseStatusHistory.greenhouse_id)
        .order_by(
            GreenhouseStatusHistory.greenhouse_id,
            GreenhouseStatusHistory.ts.desc(),
        )
        .subquery()
    )

    StatusAlias = aliased(last_status_sub)

    status_case = case(
        (StatusAlias.c.status == GreenhouseStatus.ok.value, 'Норма'),
        (StatusAlias.c.status == GreenhouseStatus.warning.value, 'Предупреждение'),
        (StatusAlias.c.status == GreenhouseStatus.error.value, 'Угроза'),
        else_=None
    ).label('status')

    metric_case = case(
        (Measurement.metric_type == MetricType.temperature.value, 'Температура'),
        (Measurement.metric_type == MetricType.humidity.value, 'Влажность'),
        (Measurement.metric_type == MetricType.pH.value, 'pH'),
        else_=None
    ).label('metric_type')

    query = (
        select(
            Greenhouse.id.label('greenhouse_id'),
            Greenhouse.name.label('greenhouse_name'),
            Region.id.label('region_id'),
            Region.name.label('region_name'),

            metric_case,
            func.avg(Measurement.value).label('mean'),
            func.stddev(Measurement.value).label('stddev'),

            status_case,
            Greenhouse.last_evaluation,
            Greenhouse.last_sync,
        )
        .select_from(Greenhouse)
        .join(Region, Region.id == Greenhouse.region_id)
        .join(StatusAlias, StatusAlias.c.greenhouse_id == Greenhouse.id, isouter=True)
        .join(Measurement,
              and_(
                  Measurement.greenhouse_id == Greenhouse.id,
                  Measurement.ts >= dt_from,
                  Measurement.ts <= dt_to
              ),
              isouter=True)
    ).group_by(
        Greenhouse.id,
        Greenhouse.name,
        Region.id,
        Region.name,
        metric_case,
        status_case,
        Greenhouse.last_evaluation,
        Greenhouse.last_sync
    )

    if region_name:
        query = query.where(Region.name.icontains(f'%{region_name}%'))
    if greenhouse_name:
        query = query.where(Greenhouse.name.icontains(f'%{greenhouse_name}%'))
    if status is not None:
        query = query.where(StatusAlias.c.status == status)

    ordering_fields = {
        'region': Region.name,
        'greenhouse': Greenhouse.name,
        'status': StatusAlias.c.status,
        'last_sync': Greenhouse.last_sync,
        'last_evaluation': Greenhouse.last_evaluation,
    }
    if ordering_field in ordering_fields:
        order_col = ordering_fields[ordering_field]
        query = query.order_by(order_col.desc() if ordered_by_desc else order_col.asc())

    result = await session.execute(query)
    rows = result.mappings().all()

    return (row for row in rows)


class RegionMeanPlug(NamedTuple):
    metric_type: int
    mean: float | None = None


async def get_region_means(session: AsyncSession, greenhouse_id: uuid.UUID, body: RefreshGreenhouseBody) -> list[
    RowMapping | RegionMeanPlug]:
    '''
    Предоставляет средние значения метрик по региону, которому принадлежит теплица
    в период с dt_from по dt_to, если разница между ними больше суток, иначе
    за последние 24 часа.
    '''
    result = await session.execute(
        select(Greenhouse.region_id).where(Greenhouse.id == greenhouse_id)
    )
    region_id = result.scalar_one_or_none()
    if region_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f'Greenhouse with id {greenhouse_id} does not exist.')

    if not body.dt_to - body.dt_from >= datetime.timedelta(hours=24):
        dt_to = datetime.datetime.now(datetime.UTC)
        dt_from = dt_to - datetime.timedelta(hours=24)
    else:
        dt_to = body.dt_to
        dt_from = body.dt_from

    query = (
        select(
            Measurement.metric_type.label('metric_type'),
            func.avg(Measurement.value).label('mean'),
        )
        .join(Greenhouse, Measurement.greenhouse_id == Greenhouse.id)
        .where(Greenhouse.region_id == region_id)
        .where(
            and_(
                Measurement.ts <= dt_to,
                Measurement.ts >= dt_from,
            )
        )
        .group_by(Measurement.metric_type)
        .order_by(Measurement.metric_type)
    )
    result = await session.execute(query)

    rows = result.mappings().all()
    return list(rows) or [RegionMeanPlug(metric_type=item.value) for item in MetricType]


async def get_greenhouse_information(session: AsyncSession, greenhouse_id: uuid.UUID) -> RowMapping:
    result = await session.execute(
        select(Greenhouse.id, Greenhouse.last_sync, Greenhouse.last_evaluation).where(Greenhouse.id == greenhouse_id)
    )
    greenhouse_mapping = result.mappings().one()
    if not greenhouse_mapping.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f'Greenhouse with id {greenhouse_id} does not exist.')

    return greenhouse_mapping


async def get_greenhouse(session: AsyncSession, greenhouse_id: uuid.UUID) -> Greenhouse:
    result = await session.execute(
        select(Greenhouse).where(Greenhouse.id == greenhouse_id)
    )
    greenhouse = result.scalar_one_or_none()
    if not greenhouse:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f'Greenhouse with id {greenhouse_id} does not exist.')

    return greenhouse


async def get_measurements(session: AsyncSession, greenhouse_id: uuid.UUID, dates: RefreshGreenhouseBody,
                           filter_params: MeasurementsFilterParams) -> Sequence[RowMapping | None]:
    query = select(
        Measurement.id,
        Measurement.greenhouse_id,
        Measurement.metric_type,
        Measurement.ts,
        Measurement.value,
        Measurement.corrected,
        Measurement.correction_reason,
        Measurement.updated_at,
        Measurement.computed_at,
        Measurement.source
    ).where(
        and_(
            Measurement.greenhouse_id == greenhouse_id,
            and_(
                Measurement.ts.between(dates.dt_from, dates.dt_to),
            )
        )
    )
    if filter_params.metric_type:
        query = query.where(Measurement.metric_type == filter_params.metric_type_enum.value)
    if filter_params.corrected:
        query = query.where(Measurement.corrected == filter_params.corrected)
    if filter_params.source:
        query = query.where(Measurement.source == filter_params.source_enum.value)
    if filter_params.ordering_field:
        ordering_map = {
            'ts': Measurement.ts,
            'updated_at': Measurement.updated_at,
            'computed_at': Measurement.computed_at,
            'metric_type': Measurement.metric_type,
        }
        if filter_params.ordering_field not in ordering_map:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                                detail=f'Ordering field {filter_params.ordering_field} is not supported.')
        ordering_field = ordering_map[filter_params.ordering_field]
        query = query.order_by(ordering_field.desc() if filter_params.order_by_desc else ordering_field.asc())
    result = await session.execute(query)
    return result.mappings().all()


async def get_measurement(session: AsyncSession, measurement_id: int) -> Measurement:
    query = select(Measurement).where(Measurement.id == measurement_id)
    result = await session.execute(query)
    result = result.scalar_one_or_none()
    if not result:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f'Measurement with id {measurement_id} does not exist.')
    return result


async def update_measurement_data(session: AsyncSession, measurement_id: int,
                                  update_data: MeasurementUpdateDict) -> RowMapping:
    stmt = (
        update(Measurement)
        .where(Measurement.id == measurement_id)
        .values(**update_data)
        .returning(
            Measurement.id,
            Measurement.greenhouse_id,
            Measurement.metric_type,
            Measurement.ts,
            Measurement.value,
            Measurement.corrected,
            Measurement.correction_reason,
            Measurement.updated_at,
            Measurement.computed_at,
            Measurement.source
        )
    )

    result = await session.execute(stmt)
    await session.commit()
    return result.mappings().one()


async def get_status_history(
        session: AsyncSession,
        greenhouse_id: uuid.UUID,
        dates: RefreshGreenhouseBody,
        filter_params: StatusHistoryFilter
) -> Sequence[RowMapping | None]:
    query = select(
        GreenhouseStatusHistory.id,
        GreenhouseStatusHistory.greenhouse_id,
        GreenhouseStatusHistory.status,
        GreenhouseStatusHistory.ts
    ).where(
        and_(
            GreenhouseStatusHistory.greenhouse_id == greenhouse_id,
            and_(
                GreenhouseStatusHistory.ts.between(dates.dt_from, dates.dt_to),
            )
        )
    )

    if filter_params.status is not None:
        query = query.where(GreenhouseStatusHistory.status == filter_params.status_enum.value)

    ordering_map = {
        'status': GreenhouseStatusHistory.status,
        'ts': GreenhouseStatusHistory.ts
    }

    if filter_params.ordering_field not in ordering_map:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'Поле для сортировки "{filter_params.ordering_field}" не поддерживается.'
                   f' Доступные значения: {ordering_map.keys()}'
        )

    ordering_field = ordering_map[filter_params.ordering_field]
    query = query.order_by(ordering_field.desc() if filter_params.order_by_desc else ordering_field.asc())

    result = await session.execute(query)
    return result.mappings().all()


async def get_evaluation_data(
        session: AsyncSession,
        greenhouse_id: uuid.UUID,
        dates: RefreshGreenhouseBody,
) -> Sequence[RowMapping | None]:
    query = select(
        Measurement.ts,
        Measurement.metric_type,
        Measurement.value,
    ).where(
        and_(
            Measurement.greenhouse_id == greenhouse_id,
            and_(
                Measurement.ts.between(dates.dt_from, dates.dt_to),
            )
        )
    ).order_by(Measurement.ts)

    result = await session.execute(query)
    return result.mappings().all()
