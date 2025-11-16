from datetime import datetime
from enum import IntEnum
from typing import Annotated

from sqlalchemy import func, BigInteger, TIMESTAMP
from sqlalchemy.orm import DeclarativeBase, mapped_column

from control.app.db.utils import generate_enum_annotated


class Base(DeclarativeBase):
    pass


class GreenhouseStatus(IntEnum):
    '''Статусы теплиц после оценивания.'''
    ok = 0
    warning = 1
    error = 2


class MetricType(IntEnum):
    '''Типы измерений в теплице.'''
    temperature = 0
    humidity = 1
    pH = 2


class Source(IntEnum):
    '''Типы источника обновления данных.'''
    auto = 0
    manual = 1


greenhouse_status = generate_enum_annotated(GreenhouseStatus)
metric_type = generate_enum_annotated(MetricType)
source = generate_enum_annotated(Source)
timestamp_now = Annotated[
    datetime,
    mapped_column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now()),
]
timestamp = Annotated[
    datetime,
    mapped_column(TIMESTAMP(timezone=True), nullable=False),
]
bigint = Annotated[
    int,
    mapped_column(BigInteger, primary_key=True, autoincrement=True),
]
