from datetime import datetime
from typing import TypedDict


class GreenhouseInfo(TypedDict):
    id: str
    name: str
    region: str


class MetricData(TypedDict):
    id: str
    data: list[tuple[datetime, int | float | None]]
