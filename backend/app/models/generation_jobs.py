# app/models/jobs.py

from datetime import datetime, timezone

from sqlmodel import Field

from app.schemas.generation_jobs import JobBase


class Job(JobBase, table=True):
    id: int | None = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id", ondelete="CASCADE")

    # When the user confirmed they have the right to use the input photo.
    # Kept as evidence of consent; null for jobs created before the checkbox.
    image_rights_confirmed_at: datetime | None = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )