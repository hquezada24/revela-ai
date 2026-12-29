"""store timestamps with time zone

Revision ID: f2a6d8b3c9e1
Revises: e4b9c2a7d1f3
Create Date: 2026-12-28 17:10:00.000000

These columns were TIMESTAMP WITHOUT TIME ZONE while the models use
UTCDateTime (timestamptz). The app sends aware UTC datetimes; Postgres
converted them to the server's TimeZone setting before storing them without
an offset, and the model then read them back as if they were UTC. On a server
whose TimeZone is not UTC every stored time was off by its UTC offset.

The conversion reads each stored value in the TimeZone setting it was written
with, current_setting('TimeZone'), which turns it back into the right instant.
That holds as long as the server's TimeZone has not changed since the rows
were written. Run this migration with the same TimeZone the app uses (do not
set PGTZ or a different timezone for it). After it, stored instants no longer
depend on that setting.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'f2a6d8b3c9e1'
down_revision: Union[str, Sequence[str], None] = 'e4b9c2a7d1f3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (table, column, nullable)
COLUMNS = [
    ('glowupplan', 'created_at', False),
    ('job', 'started_at', True),
    ('job', 'completed_at', True),
    ('job', 'image_rights_confirmed_at', True),
    ('job', 'created_at', False),
    ('job', 'updated_at', False),
    ('photo', 'created_at', False),
    ('stylistconversation', 'created_at', False),
    ('stylistconversation', 'updated_at', False),
    ('stylistmessage', 'created_at', False),
    ('subscription', 'current_period_start', True),
    ('subscription', 'current_period_end', True),
    ('subscription', 'created_at', False),
    ('transformation', 'created_at', False),
    ('user', 'created_at', False),
    ('user', 'updated_at', False),
]


def _convert(to_timezone: bool) -> None:
    for table, column, nullable in COLUMNS:
        op.alter_column(
            table,
            column,
            existing_type=sa.DateTime(timezone=not to_timezone),
            type_=sa.DateTime(timezone=to_timezone),
            existing_nullable=nullable,
            # AT TIME ZONE goes both ways: timestamp -> timestamptz reads the
            # value in that zone; timestamptz -> timestamp writes it in it
            postgresql_using=f"\"{column}\" AT TIME ZONE current_setting('TimeZone')",
        )


def upgrade() -> None:
    _convert(to_timezone=True)


def downgrade() -> None:
    _convert(to_timezone=False)
