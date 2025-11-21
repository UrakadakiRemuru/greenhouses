import datetime

from pydantic import BaseModel


class MetricData(BaseModel):
    greenhouses: list[str]
    dt_from: datetime.datetime | None
    dt_to: datetime.datetime | None