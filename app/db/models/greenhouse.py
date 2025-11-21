import uuid

from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import mapped_column, Mapped, relationship

from app.db import Base, greenhouse_status, timestamp, timestamp_now


class Greenhouse(Base):
    __tablename__ = 'greenhouse'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str | None] = mapped_column(String(30))
    region_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('region.id'))
    region: Mapped['Region'] = relationship()
    last_sync: Mapped[timestamp | None]
    evaluation_status: Mapped[bool] = mapped_column(default=False)
    last_evaluation: Mapped[timestamp | None]


class GreenhouseStatusHistory(Base):
    __tablename__ = 'greenhouse_status_history'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    greenhouse_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('greenhouse.id'))
    greenhouse: Mapped['Greenhouse'] = relationship()
    status: Mapped[greenhouse_status]
    ts: Mapped[timestamp_now]
