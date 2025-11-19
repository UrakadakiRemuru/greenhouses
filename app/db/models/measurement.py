import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, bigint, metric_type, timestamp_now, source, timestamp
from app.db.models import Greenhouse


class Measurement(Base):
    __tablename__ = 'measurement'
    id: Mapped[bigint]
    greenhouse_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('greenhouse.id'))
    greenhouse: Mapped['Greenhouse'] = relationship()
    metric_type: Mapped[metric_type]
    ts: Mapped[timestamp | None]
    value: Mapped[float | None]
    corrected: Mapped[bool | None] = mapped_column(default=False)
    correction_reason: Mapped[str | None] = mapped_column(String(256))
    updated_at: Mapped[timestamp | None]
    computed_at: Mapped[timestamp_now | None]
    source: Mapped[source]
