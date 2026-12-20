"""modification curb weight

Revision ID: c4e8a1f2b6d7
Revises: a7c3d2e91f40
Create Date: 2026-12-20 23:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4e8a1f2b6d7'
down_revision: Union[str, Sequence[str], None] = 'a7c3d2e91f40'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('modifications', sa.Column('weight', sa.Integer(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('modifications', 'weight')
