import datetime
import uuid
from typing import Literal, Self, Annotated

from app.db import MetricType
from app.db.utils import Source, GreenhouseStatus

metric_type_literal = Literal['Температура', 'Влажность', 'pH']
greenhouse_status_literal = Literal['Норма', 'Предупреждение', 'Угроза']

from typing import Literal
from pydantic import BaseModel, Field, model_validator, field_serializer, field_validator


class GreenhouseFilterParams(BaseModel):
    '''
    Параметры фильтрации данных по теплицам.
    '''
    region_name: str | None = Field(
        title='Наименование региона',
        description='Параметр фильтрации по наименованию региона.',
        max_length=30,
        default=None
    )
    greenhouse_name: str | None = Field(
        title='Наименование теплицы',
        description='Параметра фильтрации по названию теплицы.',
        max_length=50,
        default=None
    )

    status: greenhouse_status_literal | None = Field(
        title='Статус теплицы',
        description='Фильтр по текущему состоянию теплицы.',
        default=None
    )

    ordering_field: Literal['region', 'greenhouse', 'status', 'last_sync', 'last_evaluation'] | None = Field(
        title='Поле для сортировки',
        description='Поле, по которому требуется отсортировать результат.',
        default='greenhouse'
    )

    order_by_desc: bool = Field(
        title='Сортировка по убыванию',
        description='True — сортировка по убыванию, False — по возрастанию.',
        default=False
    )


class MetricData(BaseModel):
    type: metric_type_literal
    mean: float | None
    stddev: float | None


class GreenhouseStatistics(BaseModel):
    greenhouse_id: uuid.UUID
    greenhouse_name: str
    region_id: uuid.UUID
    region_name: str
    metrics: list[MetricData] | None
    status: greenhouse_status_literal | None
    last_evaluation: datetime.datetime | None
    last_sync: datetime.datetime | None


class RefreshGreenhouseBody(BaseModel):
    dt_from: datetime.datetime | None = None
    dt_to: datetime.datetime | None = None

    @model_validator(mode='after')
    def validate_dates(self) -> Self:
        if (self.dt_from and not self.dt_to) or (not self.dt_from and self.dt_to):
            raise ValueError('Вы должны предоставить либо обе даты, либо не одной.')
        if self.dt_from and self.dt_to and self.dt_from >= self.dt_to:
            raise ValueError('Время начала анализа должно быть меньше времени конца.')
        return self


METRIC_TYPE_MAP: dict[MetricType, metric_type_literal] = {
    MetricType.temperature: 'Температура',
    MetricType.humidity: 'Влажность',
    MetricType.pH: 'pH',
}

SOURCE_MAP: dict[Source, str] = {
    Source.auto: 'Автоматическое обновление данных',
    Source.manual: 'Ручное обновление данных',
}

METRIC_TYPE_REVERSE_MAP = {v: k for k, v in METRIC_TYPE_MAP.items()}
SOURCE_REVERSE_MAP = {v: k for k, v in SOURCE_MAP.items()}

OrderingFieldLiteral = Literal['ts', 'updated_at', 'computed_at', 'metric_type']


class MeasurementsFilterParams(BaseModel):
    '''
    Модель для фильтрации и сортировки метрик
    '''
    metric_type: Annotated[
        metric_type_literal | None,
        Field(
            default=None,
            description='Тип метрики',
            examples=['Температура', 'Влажность', 'pH'],
            json_schema_extra={
                'available_values': list(METRIC_TYPE_MAP.keys())
            }
        )
    ]

    corrected: Annotated[
        bool | None,
        Field(
            default=None,
            description='Флаг корректировки данных',
            examples=[True, False]
        )
    ]

    source: Annotated[
        Literal['Автоматическое обновление данных', 'Ручное обновление данных'] | None,
        Field(
            default=None,
            description='Источник данных',
            examples=['Автоматическое обновление данных', 'Ручное обновление данных'],
            json_schema_extra={
                'available_values': list(SOURCE_MAP.keys())
            }
        )
    ]

    ordering_field: Annotated[
        OrderingFieldLiteral | None,
        Field(
            default=None,
            description='Поле для сортировки',
            examples=['ts', 'updated_at', 'computed_at', 'metric_type']
        )
    ]

    order_by_desc: Annotated[
        bool,
        Field(
            default=False,
            description='Сортировка по убыванию',
            examples=[True, False]
        )
    ]

    @field_validator('metric_type', mode='after')
    @classmethod
    def validate_metric_type(cls, v):
        if v is None:
            return None
        if v not in METRIC_TYPE_REVERSE_MAP:
            raise ValueError(
                f'Недопустимый тип метрики: {v}. '
                f'Допустимые значения: {', '.join(METRIC_TYPE_MAP.values())}'
            )
        return v

    @field_validator('source', mode='after')
    @classmethod
    def validate_source(cls, v):
        if v is None:
            return None
        if v not in SOURCE_REVERSE_MAP:
            raise ValueError(
                f'Недопустимый источник данных: {v}. '
                f'Допустимые значения: {', '.join(SOURCE_MAP.values())}'
            )
        return v

    @property
    def metric_type_enum(self) -> MetricType | None:
        if self.metric_type is None:
            return None
        return METRIC_TYPE_REVERSE_MAP[self.metric_type]

    @property
    def source_enum(self) -> Source | None:
        if self.source is None:
            return None
        return SOURCE_REVERSE_MAP[self.source]


class MeasurementUpdateRequest(BaseModel):
    value: float | None = Field(
        None,
        description='Новое значение измерения',
        examples=[25.5, 18.3]
    )
    correction_reason: str | None = Field(
        None,
        description='Причина коррекции',
        examples=['Калибровка датчика', 'Ручное исправление'],
        max_length=256
    )


class MeasurementResponse(BaseModel):
    id: int
    greenhouse_id: uuid.UUID = Field(repr=False)
    metric_type: MetricType
    ts: datetime.datetime
    value: float
    corrected: bool = False
    correction_reason: str | None = None
    updated_at: datetime.datetime | None = None
    computed_at: datetime.datetime
    source: Source

    @field_serializer('metric_type')
    def serialize_metric_type(self, metric_type: MetricType) -> metric_type_literal:
        return METRIC_TYPE_MAP[metric_type]

    @field_serializer('source')
    def serialize_source(self, source: Source) -> str:
        return SOURCE_MAP[source]


GREENHOUSE_STATUS_MAP: dict[GreenhouseStatus, greenhouse_status_literal] = {
    GreenhouseStatus.ok: 'Норма',
    GreenhouseStatus.warning: 'Предупреждение',
    GreenhouseStatus.error: 'Угроза',
}
GREENHOUSE_STATUS_REVERSE_MAP = {v: k for k, v in GREENHOUSE_STATUS_MAP.items()}


class StatusHistoryFilter(BaseModel):
    status: greenhouse_status_literal | None = Field(
        None,
        description='Фильтр по статусу',
        examples=['Норма', 'Предупреждение', 'Угроза']
    )
    ordering_field: Literal['status', 'ts'] = Field(
        'ts',
        description='Поле для сортировки',
        examples=['status', 'ts']
    )
    order_by_desc: bool = Field(
        False,
        description='Сортировка по убыванию',
        examples=[True, False]
    )

    @property
    def status_enum(self) -> GreenhouseStatus | None:
        if self.status is None:
            return None
        return GREENHOUSE_STATUS_REVERSE_MAP[self.status]


class GreenhouseStatusHistoryResponse(BaseModel):
    id: uuid.UUID = Field(repr=False)
    status: GreenhouseStatus = Field(
        description='Статус теплицы',
        title='Статус теплицы'
    )
    ts: datetime.datetime = Field(
        description='Время изменения статуса',
        examples=['2024-01-15T10:30:00Z'],
        title='Время изменения'
    )
    greenhouse_id: uuid.UUID = Field(
        description='ID теплицы',
        examples=['123e4567-e89b-12d3-a456-426614174000'],
        title='Идентификационный номер теплицы',
        repr=False,
    )

    @field_serializer('status')
    def serialize_status(self, status: GreenhouseStatus) -> greenhouse_status_literal:
        '''Сериализатор для преобразования статуса в читаемый вид'''
        return GREENHOUSE_STATUS_MAP[status]
