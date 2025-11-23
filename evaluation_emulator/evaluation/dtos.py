import datetime

from pydantic import BaseModel, Field


class MeasurementsPayload(BaseModel):
    data: list[tuple[datetime.datetime, float, float, float]] = Field(
        description="Список кортежей (время, температура, влажность, pH)",
        examples=[[
            ("2024-01-15T10:00:00", 25.5, 60.2, 6.8),
            ("2024-01-15T11:00:00", 26.1, 58.7, 6.9)
        ]]
    )