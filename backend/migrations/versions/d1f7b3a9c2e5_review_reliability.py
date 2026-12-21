"""owner reliability rating in reviews

Revision ID: d1f7b3a9c2e5
Revises: c4e8a1f2b6d7
Create Date: 2026-12-21 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd1f7b3a9c2e5'
down_revision: Union[str, Sequence[str], None] = 'c4e8a1f2b6d7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('reviews', sa.Column('reliability', sa.Integer(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('reviews', 'reliability')
