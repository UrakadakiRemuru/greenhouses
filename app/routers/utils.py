import datetime
from typing import Literal, Generator

from fastapi import HTTPException, status
from sqlalchemy import RowMapping

from app.db.utils import GreenhouseStatus
from .dtos import GreenhouseStatistics, MetricData

STATUS_MAPPING = {
    "Норма": GreenhouseStatus.ok.value,
    "Предупреждение": GreenhouseStatus.warning.value,
    "Угроза": GreenhouseStatus.error.value,
}


def get_time(dt_from: datetime.datetime | None, dt_to: datetime.datetime | None) -> tuple[
    datetime.datetime, datetime.datetime]:
    if dt_from and dt_to and dt_from >= dt_to:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="dt_from cannot be later than dt_to.",
        )
    if not dt_from and not dt_to:
        dt_to = datetime.datetime.now(datetime.UTC)
        dt_from = dt_to - datetime.timedelta(hours=24)

    if not dt_from and dt_to:
        dt_from = dt_to - datetime.timedelta(hours=24)

    if not dt_to and dt_from:
        dt_to = datetime.datetime.now(datetime.UTC)

    return dt_from, dt_to


def get_internal_status(status_repr: Literal["Норма", "Предупреждение", "Угроза"] | None):
    '''Преобразует человеко-читаемое значение статуса в хранимое в бд.'''
    return STATUS_MAPPING[status_repr] if status_repr in STATUS_MAPPING else None


def prepare_statistics(rows_generator: Generator[RowMapping, None, None]) -> list[GreenhouseStatistics]:
    '''Подготавливает данные со статистикой по теплицам для сериализации.'''
    d: dict[str, GreenhouseStatistics] = {}
    for row in rows_generator:
        if row.greenhouse_id not in d:
            d[row.greenhouse_id] = GreenhouseStatistics(
                greenhouse_id=row.greenhouse_id,
                greenhouse_name=row.greenhouse_name,
                region_id=row.region_id,
                region_name=row.region_name,
                metrics=[MetricData(
                    type=row.metric_type,
                    mean=row.mean,
                    stddev=row.stddev
                )] if row.metric_type else None,
                status=row.status,
                last_evaluation=row.last_evaluation,
                last_sync=row.last_sync
            )
        else:
            if row.metric_type is not None:
                if d[row.greenhouse_id].metrics:
                    d[row.greenhouse_id].metrics.append(MetricData(
                        type=row.metric_type,
                        mean=row.mean,
                        stddev=row.stddev
                    ))
                else:
                    d[row.greenhouse_id].metrics = [MetricData(
                        type=row.metric_type,
                        mean=row.mean,
                        stddev=row.stddev
                    )]
    return list(d.values())
