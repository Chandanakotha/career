"""Add file metadata columns to Resume (file_size, file_type)

Revision ID: c7d8e9f0a1b2
Revises: 30c5cbe6d295
Create Date: 2026-07-10 20:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c7d8e9f0a1b2'
down_revision: Union[str, Sequence[str], None] = '30c5cbe6d295'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add file_size (bytes) and file_type (extension) to the resumes table.
    # server_default backfills existing rows so the columns can be NOT NULL.
    op.add_column(
        'resumes',
        sa.Column('file_size', sa.BigInteger(), nullable=False, server_default='0'),
    )
    op.add_column(
        'resumes',
        sa.Column('file_type', sa.String(), nullable=False, server_default=''),
    )
    # Drop the server_defaults now that existing rows are backfilled; the app
    # always supplies these values explicitly on insert.
    op.alter_column('resumes', 'file_size', server_default=None)
    op.alter_column('resumes', 'file_type', server_default=None)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('resumes', 'file_type')
    op.drop_column('resumes', 'file_size')
