"""Rename UserCreate hashed_password to password

Revision ID: 874726982bdd
Revises: 4ad05d914523
Create Date: 2026-07-04 11:40:07.831655

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '874726982bdd'
down_revision: Union[str, Sequence[str], None] = '4ad05d914523'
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
