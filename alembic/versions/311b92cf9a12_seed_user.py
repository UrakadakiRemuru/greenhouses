"""seed user

Revision ID: 311b92cf9a12
Revises: a8487a694d63
Create Date: 2025-11-16 16:44:17.629741

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session

from control.app.models import User

# revision identifiers, used by Alembic.
revision: str = '311b92cf9a12'
down_revision: Union[str, Sequence[str], None] = 'a8487a694d63'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    session = Session(bind=bind)
    session.add(User(username='admin', email='admin@bk.com', password='admin'))
    session.commit()
    session.close()

def downgrade() -> None:
    """Downgrade schema."""
    bind = op.get_bind()
    session = Session(bind=bind)
    session.query(User).delete(synchronize_session=False)
    session.commit()
    session.close()
