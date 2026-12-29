"""Update User model

Revision ID: 8aba6f38e2fa
Revises: c348e1b88b42
Create Date: 2026-06-30 10:19:29.870956

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '8aba6f38e2fa'
down_revision: Union[str, Sequence[str], None] = 'c348e1b88b42'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # No-op. This migration dropped tables that the empty first migration
    # never created, so it broke new databases. 8b8816e93b35 now creates the
    # schema these steps ended with; see its docstring.
    pass


def downgrade() -> None:
    # No-op. This migration dropped tables that the empty first migration
    # never created, so it broke new databases. 8b8816e93b35 now creates the
    # schema these steps ended with; see its docstring.
    pass
