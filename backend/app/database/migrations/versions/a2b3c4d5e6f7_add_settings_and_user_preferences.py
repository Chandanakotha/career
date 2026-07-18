"""Settings & user preferences (Stage 15)

Adds the profile / session columns the settings module needs on `users`, a
sender name on `email_campaign_configs`, and rebuilds `settings` into a real
per-user preferences table.

The three original `settings` columns (daily_email_limit, send_time, timezone)
are dropped: they duplicated `email_campaign_configs`, which is what the Stage 12
scheduler actually reads, and nothing ever read the copies here. Dropping them
leaves one source of truth per setting.

Revision ID: a2b3c4d5e6f7
Revises: d4e5f6a7b8c9
Create Date: 2026-07-15 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a2b3c4d5e6f7'
down_revision: Union[str, Sequence[str], None] = 'd4e5f6a7b8c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# (name, column) pairs for the new preference columns on `settings`.
_SETTING_COLUMNS = [
    ('notify_email_verification', sa.Boolean(), True),
    ('notify_ats_complete', sa.Boolean(), True),
    ('notify_jd_match', sa.Boolean(), True),
    ('notify_campaign', sa.Boolean(), True),
    ('notify_application_reminders', sa.Boolean(), True),
    ('notify_product_updates', sa.Boolean(), True),
    ('auto_run_ats', sa.Boolean(), False),
]

_SETTING_STRING_COLUMNS = [
    ('resume_sort_order', 'newest'),
    ('default_application_status', 'Applied'),
    ('default_application_sort', 'newest'),
    ('default_application_filter', 'All'),
]

_USER_STRING_COLUMNS = [
    'pending_email', 'job_title', 'linkedin_url',
    'github_url', 'portfolio_url', 'avatar_key',
]


def upgrade() -> None:
    """Upgrade schema."""
    # ----- users: profile + session tracking -----
    for name in _USER_STRING_COLUMNS:
        op.add_column('users', sa.Column(name, sa.String(), nullable=True))
    op.add_column('users', sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('sessions_valid_from', sa.DateTime(timezone=True), nullable=True))

    # ----- email_campaign_configs: sender display name (used by dispatch) -----
    op.add_column('email_campaign_configs', sa.Column('sender_name', sa.String(), nullable=True))

    # ----- settings: drop the EmailCampaignConfig duplicates, add preferences -----
    # server_default is set so the columns can be NOT NULL on tables with
    # existing rows; the model supplies the same defaults for new rows.
    # sa.true()/sa.false() render per-dialect (true/false on Postgres, 1/0 on
    # SQLite) — a literal text('1') is rejected by Postgres for a boolean column.
    for name, type_, default in _SETTING_COLUMNS:
        op.add_column(
            'settings',
            sa.Column(name, type_, nullable=False, server_default=sa.true() if default else sa.false()),
        )
    for name, default in _SETTING_STRING_COLUMNS:
        op.add_column(
            'settings',
            sa.Column(name, sa.String(), nullable=False, server_default=default),
        )

    with op.batch_alter_table('settings') as batch:
        batch.drop_column('daily_email_limit')
        batch.drop_column('send_time')
        batch.drop_column('timezone')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column('settings', sa.Column('daily_email_limit', sa.Integer(), nullable=False, server_default='50'))
    op.add_column('settings', sa.Column('send_time', sa.String(), nullable=True, server_default='09:00'))
    op.add_column('settings', sa.Column('timezone', sa.String(), nullable=False, server_default='UTC'))

    with op.batch_alter_table('settings') as batch:
        for name, _ in _SETTING_STRING_COLUMNS:
            batch.drop_column(name)
        for name, _, _default in _SETTING_COLUMNS:
            batch.drop_column(name)

    op.drop_column('email_campaign_configs', 'sender_name')

    with op.batch_alter_table('users') as batch:
        batch.drop_column('sessions_valid_from')
        batch.drop_column('last_login_at')
        for name in reversed(_USER_STRING_COLUMNS):
            batch.drop_column(name)
