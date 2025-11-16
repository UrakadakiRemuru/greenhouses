"""seed regions

Revision ID: a8487a694d63
Revises: 84ff2986f73f
Create Date: 2025-11-16 16:41:28.777964

"""
import os
import string
from typing import Sequence, Union

from alembic import op
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from control.app.models import (Region, )

load_dotenv()

# revision identifiers, used by Alembic.
revision: str = 'a8487a694d63'
down_revision: Union[str, Sequence[str], None] = '84ff2986f73f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

regions_amount = int(os.getenv("REGIONS_AMOUNT")) if os.getenv("REGIONS_AMOUNT").isdigit() else None


def upgrade() -> None:
    """Upgrade schema."""
    if regions_amount is None:
        raise ValueError('You should provide REGIONS_AMOUNT digit variable in .env file.')
    bind = op.get_bind()
    session = Session(bind=bind)
    regions = [Region(name=f'Region {string.ascii_letters[num]}') for num in range(regions_amount)]
    session.add_all(regions)
    session.commit()
    session.close()


def downgrade() -> None:
    """Downgrade schema."""
    bind = op.get_bind()
    session = Session(bind=bind)
    session.query(Region).delete(synchronize_session=False)
    session.commit()
    session.close()
