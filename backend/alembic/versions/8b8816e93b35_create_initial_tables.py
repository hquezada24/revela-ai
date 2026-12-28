"""Create initial tables

Revision ID: 8b8816e93b35
Revises:
Create Date: 2026-06-25 10:25:31.327437

The first tables were created outside Alembic (SQLModel create_all), so this
migration used to be empty and the history could not build a new database.
It now creates the schema as it stood at ab3f75f54220, the point where the
migrations started describing real changes (d9da97331454 onwards). The
migrations from c348e1b88b42 to ab3f75f54220 only dropped and recreated tables
by hand and are now no-ops.

Databases that already ran these revisions are not affected: Alembic never
runs a migration twice.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '8b8816e93b35'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ENUM_TYPES = ('preferredlanguage', 'jobstatus', 'transformationcategory')


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('user',
    sa.Column('email', sa.VARCHAR(), nullable=False),
    sa.Column('age', sa.INTEGER(), nullable=True),
    sa.Column('profile_photo_url', sa.VARCHAR(), nullable=True),
    sa.Column('preferred_language', postgresql.ENUM('ES', 'EN', 'FR', 'DE', 'JP', name='preferredlanguage'), nullable=False),
    sa.Column('id', sa.INTEGER(), nullable=False),
    sa.Column('hashed_password', sa.VARCHAR(), nullable=False),
    sa.Column('onboarding_completed', sa.BOOLEAN(), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(), nullable=False),
    sa.PrimaryKeyConstraint('id', name='user_pkey'),
    )
    op.create_index('ix_user_age', 'user', ['age'], unique=False)

    op.create_table('glowupplan',
    sa.Column('id', sa.INTEGER(), nullable=False),
    sa.Column('user_id', sa.INTEGER(), nullable=False),
    sa.Column('goal', sa.VARCHAR(length=100), nullable=False),
    sa.Column('budget', sa.DOUBLE_PRECISION(precision=53), nullable=True),
    sa.Column('recommendations', postgresql.JSON(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], name='glowupplan_user_id_fkey'),
    sa.PrimaryKeyConstraint('id', name='glowupplan_pkey')
    )

    op.create_table('job',
    sa.Column('status', postgresql.ENUM('QUEUED', 'PROCESSING', 'COMPLETED', 'FAILED', name='jobstatus'), nullable=False),
    sa.Column('progress', sa.INTEGER(), nullable=True),
    sa.Column('error_message', sa.VARCHAR(), nullable=True),
    sa.Column('output', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('started_at', postgresql.TIMESTAMP(), nullable=True),
    sa.Column('completed_at', postgresql.TIMESTAMP(), nullable=True),
    sa.Column('id', sa.INTEGER(), nullable=False),
    sa.Column('user_id', sa.INTEGER(), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], name='job_user_id_fkey'),
    sa.PrimaryKeyConstraint('id', name='job_pkey')
    )

    op.create_table('photo',
    sa.Column('id', sa.INTEGER(), nullable=False),
    sa.Column('user_id', sa.INTEGER(), nullable=False),
    sa.Column('storage_key', sa.VARCHAR(), nullable=False),
    sa.Column('public_url', sa.VARCHAR(), nullable=True),
    sa.Column('width', sa.INTEGER(), nullable=True),
    sa.Column('height', sa.INTEGER(), nullable=True),
    sa.Column('mime_type', sa.VARCHAR(), nullable=True),
    sa.Column('file_size_bytes', sa.INTEGER(), nullable=True),
    sa.Column('is_deleted', sa.BOOLEAN(), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], name='photo_user_id_fkey'),
    sa.PrimaryKeyConstraint('id', name='photo_pkey')
    )

    op.create_table('stylistconversation',
    sa.Column('id', sa.INTEGER(), nullable=False),
    sa.Column('user_id', sa.INTEGER(), nullable=False),
    sa.Column('title', sa.VARCHAR(length=255), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], name='stylistconversation_user_id_fkey'),
    sa.PrimaryKeyConstraint('id', name='stylistconversation_pkey')
    )

    op.create_table('subscription',
    sa.Column('id', sa.INTEGER(), nullable=False),
    sa.Column('user_id', sa.INTEGER(), nullable=False),
    sa.Column('status', sa.VARCHAR(length=50), nullable=False),
    sa.Column('provider', sa.VARCHAR(length=50), nullable=True),
    sa.Column('provider_subscription_id', sa.VARCHAR(length=255), nullable=True),
    sa.Column('current_period_start', postgresql.TIMESTAMP(), nullable=True),
    sa.Column('current_period_end', postgresql.TIMESTAMP(), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False),
    sa.Column('plan', sa.VARCHAR(length=50), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], name='subscription_user_id_fkey'),
    sa.PrimaryKeyConstraint('id', name='subscription_pkey')
    )

    op.create_table('stylistmessage',
    sa.Column('id', sa.INTEGER(), nullable=False),
    sa.Column('conversation_id', sa.INTEGER(), nullable=False),
    sa.Column('role', sa.VARCHAR(length=20), nullable=False),
    sa.Column('content', sa.VARCHAR(), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False),
    sa.ForeignKeyConstraint(['conversation_id'], ['stylistconversation.id'], name='stylistmessage_conversation_id_fkey'),
    sa.PrimaryKeyConstraint('id', name='stylistmessage_pkey')
    )

    op.create_table('transformation',
    sa.Column('category', postgresql.ENUM('VIRTUAL_TRY_ON', 'OUTFIT_RECOMMENDATION', 'COLOR_ANALYSIS', 'HAIR_STUDIO', 'MAKEUP_STUDIO', 'ACCESSORIES', 'OUTFIT_COMPLETION', 'PROFESSIONAL_PHOTOS', name='transformationcategory'), nullable=False),
    sa.Column('prompt', sa.VARCHAR(), nullable=False),
    sa.Column('result_image_url', sa.VARCHAR(), nullable=True),
    sa.Column('settings', postgresql.JSON(astext_type=sa.Text()), nullable=True),
    sa.Column('id', sa.INTEGER(), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False),
    sa.Column('user_id', sa.INTEGER(), nullable=True),
    sa.Column('photo_id', sa.INTEGER(), nullable=True),
    sa.Column('job_id', sa.INTEGER(), nullable=True),
    sa.ForeignKeyConstraint(['job_id'], ['job.id'], name='transformation_job_id_fkey'),
    sa.ForeignKeyConstraint(['photo_id'], ['photo.id'], name='transformation_photo_id_fkey'),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], name='transformation_user_id_fkey'),
    sa.PrimaryKeyConstraint('id', name='transformation_pkey')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('transformation')
    op.drop_table('stylistmessage')
    op.drop_table('subscription')
    op.drop_table('stylistconversation')
    op.drop_table('photo')
    op.drop_table('job')
    op.drop_table('glowupplan')
    op.drop_index('ix_user_age', table_name='user')
    op.drop_table('user')
    # drop_table does not remove the Postgres enum types the tables used
    for name in ENUM_TYPES:
        sa.Enum(name=name).drop(op.get_bind(), checkfirst=True)
