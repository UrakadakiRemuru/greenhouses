import datetime
from typing import Literal, Generator, TypedDict, Sequence

from fastapi import HTTPException, status
from sqlalchemy import RowMapping

from app.db.utils import GreenhouseStatus, MetricType
from .dtos import GreenhouseStatistics, MetricData, MeasurementUpdateRequest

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


class MeasurementUpdateDict(TypedDict):
    value: float | None
    corrected: bool | None
    correction_reason: str | None
    updated_at: datetime.datetime | None


def prepare_measurement_update_data(data: MeasurementUpdateRequest) -> MeasurementUpdateDict:
    update_values = MeasurementUpdateDict()

    if data.value is not None:
        update_values["value"] = data.value
        update_values["corrected"] = True

    if data.correction_reason is not None:
        update_values["correction_reason"] = data.correction_reason

    update_values["updated_at"] = datetime.datetime.now(datetime.UTC)

    return update_values


def prepare_evaluation_data(data: Sequence[RowMapping]) -> list[tuple[datetime.datetime, float, float, float]]:
    grouped_data = {}

    for item in data:
        ts = item.ts
        metric_type = item.metric_type
        value = item.value
        hour_key = ts.replace(minute=0, second=0, microsecond=0)
        if hour_key in grouped_data:
            grouped_data[hour_key][MetricType(metric_type).name] = value
        else:
            grouped_data[hour_key] = {MetricType(metric_type).name: value}

    result_data = []
    for hour_key in sorted(grouped_data.keys()):
        data = grouped_data[hour_key]
        result_data.append([
            hour_key.isoformat(),
            data.get('temperature'),
            data.get('humidity'),
            data.get('pH')
        ])

    return result_data
