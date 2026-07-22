"""Add recovery_code_hash to users (email-free password reset).

Adds a single nullable column holding the bcrypt hash of the user's recovery
code. Nullable so it applies cleanly to existing rows: accounts created before
this feature have no code until they regenerate one from a logged-in session.

Revision ID: d1e2f3a4b5c6
Revises: a2b3c4d5e6f7
Create Date: 2026-07-19 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd1e2f3a4b5c6'
down_revision: Union[str, Sequence[str], None] = 'a2b3c4d5e6f7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('users', sa.Column('recovery_code_hash', sa.String(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users', 'recovery_code_hash')
