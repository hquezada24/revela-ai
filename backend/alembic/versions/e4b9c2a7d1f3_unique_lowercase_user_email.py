"""unique, lowercase user email

Revision ID: e4b9c2a7d1f3
Revises: c5d1e7a2b9f4
Create Date: 2026-12-28 17:00:00.000000

Sign-up only checked in the application whether an email was taken, so two
simultaneous requests could create two accounts with the same email (and
each would receive the free sign-up tokens). The app now stores emails in
lowercase; this migration lowercases the existing ones and adds a unique
index, so the database refuses the duplicate.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e4b9c2a7d1f3'
down_revision: Union[str, Sequence[str], None] = 'c5d1e7a2b9f4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    duplicates = bind.execute(sa.text(
        'SELECT lower(trim(email)) AS email, count(*) FROM "user" '
        'GROUP BY lower(trim(email)) HAVING count(*) > 1'
    )).all()
    if duplicates:
        # Merging accounts means choosing whose jobs and tokens to keep: a
        # person has to decide, so stop instead of guessing
        listed = ", ".join(f"{row.email} ({row.count} accounts)" for row in duplicates)
        raise RuntimeError(
            f"Cannot make user.email unique, these emails have several accounts: "
            f"{listed}. Merge or delete the extra accounts, then run the migration again."
        )

    op.execute(
        'UPDATE "user" SET email = lower(trim(email)) '
        'WHERE email <> lower(trim(email))'
    )
    op.create_index(op.f('ix_user_email'), 'user', ['email'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_user_email'), table_name='user')
    # The original capitalization of emails is not restored: it was not kept
