"""Create input_data column

Revision ID: 8956e12039a9
Revises: c42615144754
Create Date: 2026-07-14 11:01:25.003186

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '8956e12039a9'
down_revision: Union[str, Sequence[str], None] = 'c42615144754'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "job",
        sa.Column(
            "input_data",
            postgresql.JSONB(),
            nullable=True,
        ),
    )

def downgrade() -> None:
    op.drop_column("job", "input_data")
