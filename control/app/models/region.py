import uuid

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from control.app.db import Base


class Region(Base):
    __tablename__ = 'region'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str | None] = mapped_column(String(30))
