"""signup token grant, yearly plan prices and plans matching the pricing page

Revision ID: c5d1e7a2b9f4
Revises: a7d3e9c41b52
Create Date: 2026-12-28 12:00:00.000000

The plan rows seeded in 88e86b984952 (Starter $9.99 / 60 tokens, Pro $19.99 /
160 tokens) never matched the pricing page. They become the page's plans:
Pro $10.99 or $107.88/yr with 70 tokens a month, and Premium $24.99 or
$239.88/yr with 200 tokens a month. Rows are updated in place, so their ids
(and any subscription pointing at them) stay the same.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c5d1e7a2b9f4'
down_revision: Union[str, Sequence[str], None] = 'a7d3e9c41b52'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (old code, new code, new name, monthly tokens, monthly cents, yearly cents).
# "pro" is renamed before "starter" takes its code, so the unique index on
# code never sees two rows named "pro".
PLAN_UPDATES = [
    ('pro', 'premium', 'Premium', 200, 2499, 23988),
    ('starter', 'pro', 'Pro', 70, 1099, 10788),
]

# What 88e86b984952 seeded, restored on downgrade (in reverse order, for the
# same unique-code reason).
PLAN_ORIGINALS = [
    ('pro', 'starter', 'Starter', 60, 999),
    ('premium', 'pro', 'Pro', 160, 1999),
]


def upgrade() -> None:
    # Postgres stores the enum's member names. ADD VALUE may run inside the
    # migration's transaction (Postgres 12+) as long as nothing here uses it.
    op.execute("ALTER TYPE tokentransactionreason ADD VALUE IF NOT EXISTS 'SIGNUP_GRANT'")

    op.add_column('plan', sa.Column('yearly_price_cents', sa.Integer(), nullable=True))

    for old_code, code, name, tokens, cents, yearly in PLAN_UPDATES:
        op.execute(
            sa.text(
                "UPDATE plan SET code = :code, name = :name, monthly_tokens = :tokens, "
                "price_cents = :cents, yearly_price_cents = :yearly WHERE code = :old_code"
            ).bindparams(
                code=code, name=name, tokens=tokens, cents=cents,
                yearly=yearly, old_code=old_code,
            )
        )


def downgrade() -> None:
    for old_code, code, name, tokens, cents in PLAN_ORIGINALS:
        op.execute(
            sa.text(
                "UPDATE plan SET code = :code, name = :name, monthly_tokens = :tokens, "
                "price_cents = :cents WHERE code = :old_code"
            ).bindparams(
                code=code, name=name, tokens=tokens, cents=cents, old_code=old_code,
            )
        )

    op.drop_column('plan', 'yearly_price_cents')

    # Postgres cannot drop an enum value, so SIGNUP_GRANT stays in the type.
    # Grant rows recorded with it are kept as well: they are part of the
    # token audit trail.
