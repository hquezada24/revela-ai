import pytest
from fastapi import HTTPException
from sqlmodel import select

from app.models.token_transactions import TokenTransaction, TokenTransactionReason
from app.schemas.user import UserCreate, UserRead
from app.services import user_service
from app.services.token_service import SIGNUP_FREE_TOKENS, grant_tokens


def _new_user(migrated_db):
    return user_service.create_user(
        migrated_db, UserCreate(email="balance@example.com", password="a-long-password-123")
    )


def test_profile_shows_the_real_balance(migrated_db):
    user = _new_user(migrated_db)

    assert UserRead.model_validate(user, from_attributes=True).token_balance == SIGNUP_FREE_TOKENS


def test_manual_grant_adds_tokens_and_records_it(migrated_db):
    user = _new_user(migrated_db)

    balance = grant_tokens(migrated_db, user.id, 20)
    migrated_db.refresh(user)

    assert balance == user.token_balance == SIGNUP_FREE_TOKENS + 20
    grant = migrated_db.exec(
        select(TokenTransaction).where(
            TokenTransaction.user_id == user.id,
            TokenTransaction.reason == TokenTransactionReason.ADMIN_GRANT,
        )
    ).one()
    assert (grant.amount, grant.balance_after) == (20, balance)


def test_manual_grant_needs_an_existing_user_and_a_positive_amount(migrated_db):
    with pytest.raises(HTTPException) as exc:
        grant_tokens(migrated_db, 999_999_999, 5)
    assert exc.value.status_code == 404

    user = _new_user(migrated_db)
    with pytest.raises(ValueError):
        grant_tokens(migrated_db, user.id, 0)
