"""token transactions can be manual grants (ADMIN_GRANT)

Revision ID: b3f7c1d9e2a4
Revises: f2a6d8b3c9e1
Create Date: 2026-12-29 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b3f7c1d9e2a4'
down_revision: Union[str, Sequence[str], None] = 'f2a6d8b3c9e1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Postgres stores the enum's member names
    op.execute("ALTER TYPE tokentransactionreason ADD VALUE IF NOT EXISTS 'ADMIN_GRANT'")


def downgrade() -> None:
    # Postgres cannot drop an enum value, so ADMIN_GRANT stays in the type
    pass
