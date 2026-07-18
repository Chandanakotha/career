"""Add jd_id link to applications (Stage 9 — Mark as Applied)

Revision ID: a1b2c3d4e5f6
Revises: f0a1b2c3d4e5
Create Date: 2026-07-12 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = 'f0a1b2c3d4e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('applications', sa.Column('jd_id', sa.Integer(), nullable=True))
    op.create_index('ix_applications_user_id', 'applications', ['user_id'], unique=False)
    op.create_index('ix_applications_jd_id', 'applications', ['jd_id'], unique=False)
    op.create_foreign_key(
        'fk_applications_jd_id', 'applications', 'job_descriptions',
        ['jd_id'], ['id'], ondelete='SET NULL',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('fk_applications_jd_id', 'applications', type_='foreignkey')
    op.drop_index('ix_applications_jd_id', table_name='applications')
    op.drop_index('ix_applications_user_id', table_name='applications')
    op.drop_column('applications', 'jd_id')
