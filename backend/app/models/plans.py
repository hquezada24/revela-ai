# app/models/plans.py

from datetime import datetime, timezone

from sqlmodel import SQLModel, Field


class Plan(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    code: str = Field(max_length=50, unique=True, index=True)

    name: str = Field(max_length=100)

    monthly_tokens: int

    # Stored in cents to avoid floating point errors: $9.99 -> 999
    price_cents: int

    is_active: bool = Field(default=True)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
