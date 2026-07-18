"""Add JD matching fields (Stage 8): JD source/file_name/requirements + match breakdown/timestamps

Revision ID: f0a1b2c3d4e5
Revises: e9f0a1b2c3d4
Create Date: 2026-07-12 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f0a1b2c3d4e5'
down_revision: Union[str, Sequence[str], None] = 'e9f0a1b2c3d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Job descriptions: how it was provided + cached parsed requirements.
    op.add_column('job_descriptions', sa.Column('source', sa.String(), nullable=False, server_default='paste'))
    op.add_column('job_descriptions', sa.Column('file_name', sa.String(), nullable=True))
    op.add_column('job_descriptions', sa.Column('requirements', sa.JSON(), nullable=True))
    op.alter_column('job_descriptions', 'source', server_default=None)
    op.create_index('ix_job_descriptions_user_id', 'job_descriptions', ['user_id'], unique=False)

    # JD matches: evidence breakdown, updated_at, indexes + one-per-(resume,jd).
    op.add_column('jd_matches', sa.Column('breakdown', sa.JSON(), nullable=True))
    op.add_column(
        'jd_matches',
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_jd_matches_resume_id', 'jd_matches', ['resume_id'], unique=False)
    op.create_index('ix_jd_matches_jd_id', 'jd_matches', ['jd_id'], unique=False)
    op.create_unique_constraint('uq_jd_matches_resume_jd', 'jd_matches', ['resume_id', 'jd_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('uq_jd_matches_resume_jd', 'jd_matches', type_='unique')
    op.drop_index('ix_jd_matches_jd_id', table_name='jd_matches')
    op.drop_index('ix_jd_matches_resume_id', table_name='jd_matches')
    op.drop_column('jd_matches', 'updated_at')
    op.drop_column('jd_matches', 'breakdown')

    op.drop_index('ix_job_descriptions_user_id', table_name='job_descriptions')
    op.drop_column('job_descriptions', 'requirements')
    op.drop_column('job_descriptions', 'file_name')
    op.drop_column('job_descriptions', 'source')
