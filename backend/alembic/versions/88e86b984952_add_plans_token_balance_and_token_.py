"""add plans, token balance and token transactions

Revision ID: 88e86b984952
Revises: b65888b831fb
Create Date: 2026-12-24 17:15:05.506908

"""
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel

# revision identifiers, used by Alembic.
revision: str = '88e86b984952'
down_revision: Union[str, Sequence[str], None] = 'b65888b831fb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SUBSCRIPTION_PLAN_FK = 'subscription_plan_id_fkey'


def upgrade() -> None:
    """Upgrade schema."""
    plan_table = op.create_table('plan',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('code', sqlmodel.sql.sqltypes.AutoString(length=50), nullable=False),
    sa.Column('name', sqlmodel.sql.sqltypes.AutoString(length=100), nullable=False),
    sa.Column('monthly_tokens', sa.Integer(), nullable=False),
    sa.Column('price_cents', sa.Integer(), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_plan_code'), 'plan', ['code'], unique=True)

    op.create_table('tokentransaction',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('amount', sa.Integer(), nullable=False),
    sa.Column('reason', sa.Enum('MONTHLY_GRANT', 'GENERATION', 'REFUND', name='tokentransactionreason'), nullable=False),
    sa.Column('job_id', sa.Integer(), nullable=True),
    sa.Column('balance_after', sa.Integer(), nullable=False),
    sa.Column('created_at', sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['job.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tokentransaction_user_id'), 'tokentransaction', ['user_id'], unique=False)

    # The subscription table is empty, so the old text column can be
    # replaced by a NOT NULL foreign key without a data migration.
    op.add_column('subscription', sa.Column('plan_id', sa.Integer(), nullable=False))
    op.create_foreign_key(SUBSCRIPTION_PLAN_FK, 'subscription', 'plan', ['plan_id'], ['id'])
    op.drop_column('subscription', 'plan')

    # server_default gives existing users a balance of 0.
    op.add_column('user', sa.Column('token_balance', sa.Integer(), server_default='0', nullable=False))

    now = datetime.now(timezone.utc)
    op.bulk_insert(plan_table, [
        {"code": "starter", "name": "Starter", "monthly_tokens": 60, "price_cents": 999, "is_active": True, "created_at": now},
        {"code": "pro", "name": "Pro", "monthly_tokens": 160, "price_cents": 1999, "is_active": True, "created_at": now},
    ])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('user', 'token_balance')

    op.add_column('subscription', sa.Column('plan', sa.VARCHAR(length=50), autoincrement=False, nullable=False))
    op.drop_constraint(SUBSCRIPTION_PLAN_FK, 'subscription', type_='foreignkey')
    op.drop_column('subscription', 'plan_id')

    op.drop_index(op.f('ix_tokentransaction_user_id'), table_name='tokentransaction')
    op.drop_table('tokentransaction')
    # drop_table does not remove the Postgres enum type it created.
    sa.Enum(name='tokentransactionreason').drop(op.get_bind(), checkfirst=True)

    op.drop_index(op.f('ix_plan_code'), table_name='plan')
    op.drop_table('plan')
