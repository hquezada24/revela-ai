"""add image_rights_confirmed_at to job

Revision ID: a7d3e9c41b52
Revises: 5f1c2a9d7e30
Create Date: 2026-12-27 12:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a7d3e9c41b52'
down_revision: Union[str, Sequence[str], None] = '5f1c2a9d7e30'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Nullable: jobs created before the consent checkbox have no timestamp
    op.add_column('job', sa.Column('image_rights_confirmed_at', sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column('job', 'image_rights_confirmed_at')
