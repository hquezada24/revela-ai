from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import text
from sqlmodel import select

from app.models.token_transactions import TokenTransaction
from app.models.users import User
from app.schemas.user import UserAuthentication, UserCreate
from app.services import user_service

PASSWORD = "a-long-password-123"


def _create(db, email):
    return user_service.create_user(db, UserCreate(email=email, password=PASSWORD))


def test_email_is_stored_lowercase(migrated_db):
    user = _create(migrated_db, "  Ana.Perez@Example.COM ")

    assert user.email == "ana.perez@example.com"


def test_email_differing_only_in_case_is_taken(migrated_db):
    _create(migrated_db, "ana@example.com")

    with pytest.raises(HTTPException) as exc:
        _create(migrated_db, "ANA@example.com")
    assert exc.value.status_code == 409


def test_login_ignores_email_case(migrated_db):
    _create(migrated_db, "ana@example.com")

    user = user_service.authenticate_user(
        migrated_db, UserAuthentication(email="Ana@Example.com", password=PASSWORD)
    )
    assert user is not None


def test_database_refuses_a_duplicate_that_passed_the_check(migrated_db, monkeypatch):
    # Two simultaneous sign-ups both pass the "is it taken?" check before
    # either is saved; the unique index must stop the second one
    first = _create(migrated_db, "race@example.com")
    monkeypatch.setattr(user_service, "get_user_by_email", lambda db, email: None)

    with pytest.raises(HTTPException) as exc:
        _create(migrated_db, "race@example.com")
    assert exc.value.status_code == 409

    users = migrated_db.exec(select(User).where(User.email == "race@example.com")).all()
    assert [u.id for u in users] == [first.id]
    # The refused sign-up left no free-token grant behind
    grants = migrated_db.exec(select(TokenTransaction)).all()
    assert {g.user_id for g in grants if g.user_id is not None} <= {
        u.id for u in migrated_db.exec(select(User)).all()
    }


def test_timestamps_read_back_as_the_instant_written(migrated_db):
    # Before the timestamptz migration a server outside UTC returned these
    # shifted by its UTC offset
    before = datetime.now(timezone.utc)
    user = _create(migrated_db, "clock@example.com")
    migrated_db.expire(user)  # force a reload from the database

    assert user.created_at.tzinfo is not None
    assert before - timedelta(seconds=5) <= user.created_at <= before + timedelta(seconds=5)


def test_timestamp_columns_store_the_time_zone(migrated_db):
    naive = migrated_db.execute(text(
        "SELECT table_name || '.' || column_name FROM information_schema.columns "
        "WHERE table_schema = 'public' AND data_type = 'timestamp without time zone'"
    )).scalars().all()

    assert naive == []
