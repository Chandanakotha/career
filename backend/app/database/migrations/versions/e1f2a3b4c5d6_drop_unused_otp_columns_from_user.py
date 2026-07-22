"""Drop the unused OTP / email-verification columns from users.

The OTP-based signup verification and email-based password reset flows have been
removed from the app. Signup is instant (no verification gate) and password reset
is now recovery-code based (`users.recovery_code_hash`, revision d1e2f3a4b5c6);
the Settings email-change flow became a single immediate, password-authorized
step. That left four columns on `users` that nothing reads or writes:

    otp_code, otp_expiry, otp_attempts, pending_email

This revision drops them. `is_verified` is deliberately kept: it is still set at
signup / recovery-reset and is part of the public user API response.

Revision ID: e1f2a3b4c5d6
Revises: d2e3f4a5b6c7
Create Date: 2026-07-22 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e1f2a3b4c5d6'
down_revision: Union[str, Sequence[str], None] = 'd2e3f4a5b6c7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_column('users', 'pending_email')
    op.drop_column('users', 'otp_attempts')
    op.drop_column('users', 'otp_expiry')
    op.drop_column('users', 'otp_code')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column('users', sa.Column('otp_code', sa.String(), nullable=True))
    op.add_column('users', sa.Column('otp_expiry', sa.DateTime(timezone=True), nullable=True))
    # server_default '0' so the NOT NULL column can be re-added to a populated
    # table (the model supplies the same default for new rows); mirrors how the
    # other NOT NULL user columns are re-added on downgrade.
    op.add_column(
        'users',
        sa.Column('otp_attempts', sa.Integer(), nullable=False, server_default='0'),
    )
    op.add_column('users', sa.Column('pending_email', sa.String(), nullable=True))
