"""Update enum and password property name

Revision ID: 4ad05d914523
Revises: 94bde6a6c811
Create Date: 2026-07-04 09:00:02.588250

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '4ad05d914523'
down_revision: Union[str, Sequence[str], None] = '94bde6a6c811'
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
