"""Update user and transformation schemas

Revision ID: c348e1b88b42
Revises: 8b8816e93b35
Create Date: 2026-06-28 18:07:31.449578

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c348e1b88b42'
down_revision: Union[str, Sequence[str], None] = '8b8816e93b35'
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
