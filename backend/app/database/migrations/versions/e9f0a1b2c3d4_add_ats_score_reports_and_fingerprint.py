"""Add ats_score_reports history table + resume_fingerprint on ats_reports (Stage 7)

Revision ID: e9f0a1b2c3d4
Revises: d8e9f0a1b2c3
Create Date: 2026-07-12 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e9f0a1b2c3d4'
down_revision: Union[str, Sequence[str], None] = 'd8e9f0a1b2c3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Reuse signal for the Stage 6 analysis cache: the resume file's storage key.
    op.add_column(
        'ats_reports',
        sa.Column('resume_fingerprint', sa.String(), nullable=True),
    )

    # Append-only history of scored ATS reports (never overwritten).
    op.create_table(
        'ats_score_reports',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('resume_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('score', sa.Integer(), nullable=False),
        sa.Column('grade', sa.String(), nullable=False),
        sa.Column('resume_fingerprint', sa.String(), nullable=True),
        sa.Column('report', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['resume_id'], ['resumes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_ats_score_reports_id', 'ats_score_reports', ['id'], unique=False)
    op.create_index('ix_ats_score_reports_resume_id', 'ats_score_reports', ['resume_id'], unique=False)
    op.create_index('ix_ats_score_reports_user_id', 'ats_score_reports', ['user_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_ats_score_reports_user_id', table_name='ats_score_reports')
    op.drop_index('ix_ats_score_reports_resume_id', table_name='ats_score_reports')
    op.drop_index('ix_ats_score_reports_id', table_name='ats_score_reports')
    op.drop_table('ats_score_reports')
    op.drop_column('ats_reports', 'resume_fingerprint')
