from datetime import datetime
from typing import TypedDict, Generator


class GreenhouseInfo(TypedDict):
    id: str
    name: str
    region: str


class MetricData(TypedDict):
    id: str
    data: list[list[datetime, int | float | None]]
