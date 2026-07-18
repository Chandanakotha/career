"""Add cold email campaign (Stage 12): template signature, config, campaigns, logs

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-07-12 22:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd4e5f6a7b8c9'
down_revision: Union[str, Sequence[str], None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Email template: add signature + created_at.
    op.add_column('email_templates', sa.Column('signature', sa.Text(), nullable=True))
    op.add_column('email_templates', sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_unique_constraint('uq_email_templates_user_id', 'email_templates', ['user_id'])

    # Scheduler / campaign config (one per user).
    op.create_table(
        'email_campaign_configs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('scheduler_enabled', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('send_time', sa.String(), nullable=False, server_default='09:00'),
        sa.Column('timezone', sa.String(), nullable=False, server_default='UTC'),
        sa.Column('daily_limit', sa.Integer(), nullable=False, server_default='30'),
        sa.Column('last_run_date', sa.Date(), nullable=True),
        sa.Column('paused', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', name='uq_email_campaign_configs_user_id'),
    )
    op.create_index('ix_email_campaign_configs_user_id', 'email_campaign_configs', ['user_id'])

    # Campaign runs.
    op.create_table(
        'campaigns',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('trigger', sa.String(), nullable=False, server_default='send_now'),
        sa.Column('status', sa.String(), nullable=False, server_default='running'),
        sa.Column('attempted', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('sent', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('failed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('duration_seconds', sa.Float(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_campaigns_user_id', 'campaigns', ['user_id'])
    op.create_index('ix_campaigns_status', 'campaigns', ['status'])

    # Email logs.
    op.create_table(
        'email_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('campaign_id', sa.Integer(), nullable=True),
        sa.Column('contact_id', sa.Integer(), nullable=True),
        sa.Column('recipient', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('failure_reason', sa.Text(), nullable=True),
        sa.Column('provider_response', sa.Text(), nullable=True),
        sa.Column('sent_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['campaign_id'], ['campaigns.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['contact_id'], ['email_contacts.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_email_logs_user_id', 'email_logs', ['user_id'])
    op.create_index('ix_email_logs_campaign_id', 'email_logs', ['campaign_id'])
    op.create_index('ix_email_logs_sent_at', 'email_logs', ['sent_at'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('email_logs')
    op.drop_table('campaigns')
    op.drop_index('ix_email_campaign_configs_user_id', table_name='email_campaign_configs')
    op.drop_table('email_campaign_configs')
    op.drop_constraint('uq_email_templates_user_id', 'email_templates', type_='unique')
    op.drop_column('email_templates', 'created_at')
    op.drop_column('email_templates', 'signature')
