"""Add application tracker fields (Stage 10): notes, match snapshot, status index

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-07-12 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('applications', sa.Column('notes', sa.Text(), nullable=True))
    op.add_column('applications', sa.Column('match_score', sa.Integer(), nullable=True))
    op.add_column('applications', sa.Column('recommendation', sa.String(), nullable=True))
    op.create_index('ix_applications_status', 'applications', ['status'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_applications_status', table_name='applications')
    op.drop_column('applications', 'recommendation')
    op.drop_column('applications', 'match_score')
    op.drop_column('applications', 'notes')
