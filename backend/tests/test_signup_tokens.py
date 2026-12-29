import pytest
from fastapi import HTTPException
from sqlmodel import select

from app.models.plans import Plan
from app.models.token_transactions import TokenTransaction, TokenTransactionReason
from app.schemas.user import UserCreate
from app.services import user_service
from app.services.token_service import SIGNUP_FREE_TOKENS


def _new_user(migrated_db, email="new-user@example.com"):
    return user_service.create_user(
        migrated_db, UserCreate(email=email, password="a-long-password-123")
    )


def test_new_user_starts_with_free_tokens(migrated_db):
    user = _new_user(migrated_db)

    assert user.token_balance == SIGNUP_FREE_TOKENS


def test_signup_grant_is_recorded_as_a_transaction(migrated_db):
    user = _new_user(migrated_db)

    transactions = migrated_db.exec(
        select(TokenTransaction).where(TokenTransaction.user_id == user.id)
    ).all()
    assert len(transactions) == 1
    grant = transactions[0]
    assert grant.reason == TokenTransactionReason.SIGNUP_GRANT
    assert grant.amount == SIGNUP_FREE_TOKENS
    assert grant.balance_after == SIGNUP_FREE_TOKENS
    assert grant.job_id is None


def test_duplicate_email_grants_nothing_twice(migrated_db):
    user = _new_user(migrated_db)

    with pytest.raises(HTTPException) as exc:
        _new_user(migrated_db)
    assert exc.value.status_code == 409

    grants = migrated_db.exec(
        select(TokenTransaction).where(
            TokenTransaction.reason == TokenTransactionReason.SIGNUP_GRANT,
            TokenTransaction.user_id == user.id,
        )
    ).all()
    assert len(grants) == 1


def test_plans_match_the_pricing_page(migrated_db):
    # frontend/lib/pricing.ts SUBSCRIPTION_PLANS shows these same numbers
    plans = {p.code: p for p in migrated_db.exec(select(Plan)).all()}

    assert set(plans) == {"pro", "premium"}
    assert (plans["pro"].price_cents, plans["pro"].yearly_price_cents) == (1099, 10788)
    assert plans["pro"].monthly_tokens == 70
    assert (plans["premium"].price_cents, plans["premium"].yearly_price_cents) == (2499, 23988)
    assert plans["premium"].monthly_tokens == 200
