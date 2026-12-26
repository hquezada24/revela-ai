"""cascade user foreign keys so accounts can be deleted

Revision ID: 5f1c2a9d7e30
Revises: 88e86b984952
Create Date: 2026-12-26 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '5f1c2a9d7e30'
down_revision: Union[str, Sequence[str], None] = '88e86b984952'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (constraint, table, column, referenced table, ondelete)
FOREIGN_KEYS = [
    ('job_user_id_fkey', 'job', 'user_id', 'user', 'CASCADE'),
    ('photo_user_id_fkey', 'photo', 'user_id', 'user', 'CASCADE'),
    ('subscription_user_id_fkey', 'subscription', 'user_id', 'user', 'CASCADE'),
    ('glowupplan_user_id_fkey', 'glowupplan', 'user_id', 'user', 'CASCADE'),
    ('stylistconversation_user_id_fkey', 'stylistconversation', 'user_id', 'user', 'CASCADE'),
    ('stylistmessage_conversation_id_fkey', 'stylistmessage', 'conversation_id', 'stylistconversation', 'CASCADE'),
    ('tokentransaction_user_id_fkey', 'tokentransaction', 'user_id', 'user', 'CASCADE'),
    # Nullable links to a job/photo: keep the row if only the job/photo goes.
    ('tokentransaction_job_id_fkey', 'tokentransaction', 'job_id', 'job', 'SET NULL'),
    ('transformation_user_id_fkey', 'transformation', 'user_id', 'user', 'CASCADE'),
    ('transformation_job_id_fkey', 'transformation', 'job_id', 'job', 'SET NULL'),
    ('transformation_photo_id_fkey', 'transformation', 'photo_id', 'photo', 'SET NULL'),
]


def _recreate(ondelete_for):
    for name, table, column, referred, ondelete in FOREIGN_KEYS:
        op.drop_constraint(name, table, type_='foreignkey')
        op.create_foreign_key(
            name, table, referred, [column], ['id'], ondelete=ondelete_for(ondelete)
        )


def upgrade() -> None:
    """Upgrade schema."""
    _recreate(lambda ondelete: ondelete)


def downgrade() -> None:
    """Downgrade schema."""
    _recreate(lambda ondelete: None)
