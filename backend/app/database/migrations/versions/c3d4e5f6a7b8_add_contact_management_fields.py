"""Add contact management fields (Stage 11): phone, linkedin, notes, updated_at, indexes

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-07-12 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3d4e5f6a7b8'
down_revision: Union[str, Sequence[str], None] = 'b2c3d4e5f6a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('email_contacts', sa.Column('phone', sa.String(), nullable=True))
    op.add_column('email_contacts', sa.Column('linkedin', sa.String(), nullable=True))
    op.add_column('email_contacts', sa.Column('notes', sa.Text(), nullable=True))
    op.add_column(
        'email_contacts',
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    # Backfill status then enforce NOT NULL with the default.
    op.execute("UPDATE email_contacts SET status = 'Not Mailed' WHERE status IS NULL")
    op.alter_column('email_contacts', 'status', nullable=False, server_default='Not Mailed')

    op.create_index('ix_email_contacts_user_id', 'email_contacts', ['user_id'], unique=False)
    op.create_index('ix_email_contacts_email', 'email_contacts', ['email'], unique=False)
    op.create_index('ix_email_contacts_status', 'email_contacts', ['status'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_email_contacts_status', table_name='email_contacts')
    op.drop_index('ix_email_contacts_email', table_name='email_contacts')
    op.drop_index('ix_email_contacts_user_id', table_name='email_contacts')
    op.alter_column('email_contacts', 'status', server_default=None)
    op.drop_column('email_contacts', 'updated_at')
    op.drop_column('email_contacts', 'notes')
    op.drop_column('email_contacts', 'linkedin')
    op.drop_column('email_contacts', 'phone')
