"""seed regions

Revision ID: a8487a694d63
Revises: 429544d75122
Create Date: 2025-11-16 16:41:28.777964

"""
import os
from typing import Sequence, Union

from alembic import op
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from app.db.models import (Region, Greenhouse)

load_dotenv()

# revision identifiers, used by Alembic.
revision: str = 'a8487a694d63'
down_revision: Union[str, Sequence[str], None] = '429544d75122'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

regions_amount = int(os.getenv('REGIONS_AMOUNT')) if os.getenv('REGIONS_AMOUNT').isdigit() else None
greenhouses_amount = int(os.getenv('GREENHOUSES_AMOUNT')) if os.getenv('GREENHOUSES_AMOUNT').isdigit() else None


def upgrade() -> None:
    """Upgrade schema."""
    if regions_amount is None:
        raise ValueError('You should provide REGIONS_AMOUNT digit variable in .env file.')
    if greenhouses_amount is None:
        raise ValueError('You should provide GREENHOUSES_AMOUNT digit variable in .env file.')
    bind = op.get_bind()
    session = Session(bind=bind)

    def alpha_index(n: int) -> str:
        """Преобразует число в индекс A, B, ..., Z, AA, AB, ..., ZZ, AAA, ..."""
        result = []
        while True:
            n, r = divmod(n, 26)
            result.append(chr(ord('A') + r))
            if n == 0:
                break
            n -= 1
        return "".join(reversed(result))

    regions = [
        Region(name=f"Region {alpha_index(num)}")
        for num in range(regions_amount)
    ]

    greenhouses = [
        Greenhouse(
            name=f"Greenhouse {alpha_index(num)}",
            region=regions[num // greenhouses_amount]
        )
        for num in range(greenhouses_amount * regions_amount)
    ]
    session.add_all(regions)
    session.add_all(greenhouses)
    session.commit()
    session.close()


def downgrade() -> None:
    """Downgrade schema."""
    bind = op.get_bind()
    session = Session(bind=bind)
    session.query(Region).delete(synchronize_session=False)
    session.query(Greenhouse).delete(synchronize_session=False)
    session.commit()
    session.close()
