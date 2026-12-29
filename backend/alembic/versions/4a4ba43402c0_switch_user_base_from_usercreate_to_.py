"""Switch User base from UserCreate to UserBase

Revision ID: 4a4ba43402c0
Revises: 874726982bdd
Create Date: 2026-07-04 12:25:55.340209

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '4a4ba43402c0'
down_revision: Union[str, Sequence[str], None] = '874726982bdd'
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
