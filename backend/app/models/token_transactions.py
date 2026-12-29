# app/models/token_transactions.py

from datetime import datetime, timezone
from enum import Enum

from sqlmodel import SQLModel, Field


class TokenTransactionReason(str, Enum):
    MONTHLY_GRANT = "monthly_grant"
    SIGNUP_GRANT = "signup_grant"
    GENERATION = "generation"
    REFUND = "refund"
    # Added by hand (scripts/grant_tokens.py): support, tests, goodwill
    ADMIN_GRANT = "admin_grant"


class TokenTransaction(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="user.id", index=True, ondelete="CASCADE")

    # Positive when tokens are added, negative when they are spent
    amount: int

    reason: TokenTransactionReason

    job_id: int | None = Field(default=None, foreign_key="job.id", ondelete="SET NULL")

    # User balance right after this transaction, for auditing
    balance_after: int

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
