"""Add ats_reports table (Stage 6 — ATS compatibility)

Revision ID: d8e9f0a1b2c3
Revises: c7d8e9f0a1b2
Create Date: 2026-07-12 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd8e9f0a1b2c3'
down_revision: Union[str, Sequence[str], None] = 'c7d8e9f0a1b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # One cached ATS compatibility report per resume. The full structured report
    # (categorised checks + summary + extracted contact info) is stored as JSON.
    # No score column — scoring arrives in Stage 7.
    op.create_table(
        'ats_reports',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('resume_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('report', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['resume_id'], ['resumes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('resume_id', name='uq_ats_reports_resume_id'),
    )
    op.create_index('ix_ats_reports_id', 'ats_reports', ['id'], unique=False)
    op.create_index('ix_ats_reports_resume_id', 'ats_reports', ['resume_id'], unique=False)
    op.create_index('ix_ats_reports_user_id', 'ats_reports', ['user_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_ats_reports_user_id', table_name='ats_reports')
    op.drop_index('ix_ats_reports_resume_id', table_name='ats_reports')
    op.drop_index('ix_ats_reports_id', table_name='ats_reports')
    op.drop_table('ats_reports')
