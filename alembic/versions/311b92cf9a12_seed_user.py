"""seed user

Revision ID: 311b92cf9a12
Revises: a8487a694d63
Create Date: 2025-11-16 16:44:17.629741

"""
import os
from typing import Sequence, Union

from alembic import op
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from app.db.models import User

# revision identifiers, used by Alembic.
revision: str = '311b92cf9a12'
down_revision: Union[str, Sequence[str], None] = 'a8487a694d63'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

load_dotenv()


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    session = Session(bind=bind)
    session.add(
        User(username=os.getenv('API_USERNAME', 'admin'), email='admin@bk.com', password=os.getenv('API_PASSWORD', 'admin')))
    session.commit()
    session.close()


def downgrade() -> None:
    """Downgrade schema."""
    bind = op.get_bind()
    session = Session(bind=bind)
    session.query(User).delete(synchronize_session=False)
    session.commit()
    session.close()
