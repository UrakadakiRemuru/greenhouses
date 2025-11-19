from datetime import datetime
from typing import Annotated

from sqlalchemy import func, BigInteger, TIMESTAMP
from sqlalchemy.orm import DeclarativeBase, mapped_column

from app.db.utils import generate_enum_annotated, GreenhouseStatus, MetricType, Source


class Base(DeclarativeBase):
    pass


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
