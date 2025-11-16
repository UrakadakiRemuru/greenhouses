import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from control.app.db import Base, bigint, metric_type, timestamp_now, source, timestamp


class AbstractMeasurement(Base):
    __abstract__ = True
    id: Mapped[bigint]
    greenhouse_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('greenhouse.id'))
    metric_type: Mapped[metric_type]
    ts: Mapped[timestamp | None]
    value: Mapped[float | None]


class RawMeasurement(AbstractMeasurement):
    __tablename__ = 'raw_measurement'


class Measurement(AbstractMeasurement):
    __tablename__ = 'measurement'

    corrected: Mapped[bool | None] = mapped_column(default=False)
    correction_reason: Mapped[str | None] = mapped_column(String(256))
    updated_at: Mapped[timestamp | None]
    computed_at: Mapped[timestamp_now | None]
    source: Mapped[source]
