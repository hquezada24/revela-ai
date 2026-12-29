import os

# Set before app modules load .env (load_dotenv does not override), so test
# runs never report to the real Sentry project.
os.environ["SENTRY_DSN"] = ""


from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from app.db.database import engine

_ALEMBIC_INI = Path(__file__).parents[1] / "alembic.ini"


@pytest.fixture
def migrated_db():
    """A session on the local Postgres, inside a transaction rolled back after.

    Skips unless the database is at the latest migration: some migrations
    (such as adding an enum value) cannot be applied inside the test's
    transaction, so the tests do not try.
    """
    try:
        connection = engine.connect()
    except OperationalError:
        pytest.skip("Postgres is not reachable")
    outer = connection.begin()
    current = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    head = ScriptDirectory.from_config(Config(str(_ALEMBIC_INI))).get_current_head()
    if current != head:
        outer.rollback()
        connection.close()
        pytest.skip(f"Database at {current}, not {head}: run `alembic upgrade head`")
    # commit() inside the code under test only releases a savepoint
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer.rollback()
        connection.close()
