import datetime
import uuid
from typing import Literal, Self

metric_type_literal = Literal['Температура', 'Влажность', 'pH']
greenhouse_status_literal = Literal['Норма', 'Предупреждение', 'Угроза']

from typing import Literal
from pydantic import BaseModel, Field, model_validator

# Твой Literal статусов
greenhouse_status_literal = Literal["Норма", "Предупреждение", "Угроза"]


class GreenhouseFilterParams(BaseModel):
    """
    Параметры фильтрации данных по теплицам.
    """
    region_name: str | None = Field(
        title="Наименование региона",
        description="Параметр фильтрации по наименованию региона.",
        max_length=30,
        default=None
    )
    greenhouse_name: str | None = Field(
        title="Наименование теплицы",
        description="Параметра фильтрации по названию теплицы.",
        max_length=50,
        default=None
    )

    status: greenhouse_status_literal | None = Field(
        title="Статус теплицы",
        description="Фильтр по текущему состоянию теплицы.",
        default=None
    )

    ordering_field: Literal['region', 'greenhouse', 'status', 'last_sync', 'last_evaluation'] | None = Field(
        title="Поле для сортировки",
        description="Поле, по которому требуется отсортировать результат.",
        default='greenhouse'
    )

    order_by_desc: bool = Field(
        title="Сортировка по убыванию",
        description="True — сортировка по убыванию, False — по возрастанию.",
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
