from unittest.mock import MagicMock

import pytest
from botocore.stub import Stubber
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from app.db.database import engine
from app.models.generation_jobs import Job
from app.models.photos import Photo
from app.models.token_transactions import TokenTransaction, TokenTransactionReason
from app.models.users import User
from app.schemas.generation_jobs import JobStatus, Tool
from app.services import user_service
from app.services.r2_storage_service import R2StorageService
from app.tasks import storage_tasks


# ---------------------------------------------------------------------------
# R2StorageService.delete_objects
# ---------------------------------------------------------------------------
@pytest.fixture
def storage(monkeypatch):
    monkeypatch.setenv("R2_BUCKET_NAME", "test-bucket")
    monkeypatch.setenv("R2_ENDPOINT", "https://r2.example.invalid")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "test")
    return R2StorageService()


def _expect_delete(stubber, keys, errors=()):
    stubber.add_response(
        "delete_objects",
        {"Errors": [{"Key": k, "Code": "InternalError"} for k in errors]},
        {
            "Bucket": "test-bucket",
            "Delete": {"Objects": [{"Key": k} for k in keys], "Quiet": True},
        },
    )


def test_delete_objects_batches_by_1000_and_returns_failed_keys(storage):
    keys = [f"generated/{i}.png" for i in range(1500)]
    with Stubber(storage.client) as stubber:
        _expect_delete(stubber, keys[:1000])
        _expect_delete(stubber, keys[1000:], errors=[keys[1200]])

        assert storage.delete_objects(keys) == [keys[1200]]
        stubber.assert_no_pending_responses()


# ---------------------------------------------------------------------------
# Dramatiq actors
# ---------------------------------------------------------------------------
def _fake_storage(monkeypatch, failed):
    fake = MagicMock()
    fake.delete_objects.return_value = failed
    monkeypatch.setattr(storage_tasks, "get_r2_storage", lambda: fake)
    return fake


def test_task_succeeds_when_every_key_is_deleted(monkeypatch):
    fake = _fake_storage(monkeypatch, failed=[])
    storage_tasks.delete_r2_objects_task.fn(["a.png", "b.png"])
    fake.delete_objects.assert_called_once_with(["a.png", "b.png"])


def test_task_raises_so_dramatiq_retries_on_partial_failure(monkeypatch):
    _fake_storage(monkeypatch, failed=["b.png"])
    with pytest.raises(storage_tasks.R2DeleteError):
        storage_tasks.delete_r2_objects_task.fn(["a.png", "b.png"])


def test_task_options_retry_and_report_when_exhausted():
    options = storage_tasks.delete_r2_objects_task.options
    assert options["max_retries"] > 0
    assert options["on_retry_exhausted"] == "report_r2_delete_failure"
    assert storage_tasks.report_r2_delete_failure.actor_name == "report_r2_delete_failure"


def test_report_failure_sends_keys_to_sentry(monkeypatch):
    captured = MagicMock()
    monkeypatch.setattr(storage_tasks.sentry_sdk, "capture_message", captured)
    storage_tasks.report_r2_delete_failure.fn(
        {"args": [["a.png"]]}, {"retries": 8, "max_retries": 8}
    )
    captured.assert_called_once()


def test_enqueue_sends_one_message_per_batch(monkeypatch):
    send = MagicMock()
    monkeypatch.setattr(storage_tasks.delete_r2_objects_task, "send", send)
    keys = [f"k{i}" for i in range(2001)]

    storage_tasks.enqueue_r2_deletion(keys)

    assert [len(call.args[0]) for call in send.call_args_list] == [1000, 1000, 1]


# ---------------------------------------------------------------------------
# delete_account against the local Postgres, inside a rolled-back transaction
# ---------------------------------------------------------------------------
def _apply_migration(connection, revision):
    import importlib.util
    from pathlib import Path

    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    path = next(Path(__file__).parents[1].glob(f"alembic/versions/{revision}_*.py"))
    spec = importlib.util.spec_from_file_location(f"migration_{revision}", path)
    module = importlib.util.module_from_spec(spec)
    with Operations.context(MigrationContext.configure(connection)):
        spec.loader.exec_module(module)
        module.upgrade()


@pytest.fixture
def db():
    try:
        connection = engine.connect()
    except OperationalError:
        pytest.skip("Postgres is not reachable")
    outer = connection.begin()
    has_cascade = connection.execute(text(
        "SELECT delete_rule FROM information_schema.referential_constraints "
        "WHERE constraint_name = 'job_user_id_fkey'"
    )).scalar() == "CASCADE"
    if not has_cascade:
        # DB not migrated yet: apply the cascade migration inside the
        # transaction, so it is rolled back with everything else
        _apply_migration(connection, "5f1c2a9d7e30")
    has_consent_column = connection.execute(text(
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_name = 'job' AND column_name = 'image_rights_confirmed_at'"
    )).scalar() is not None
    if not has_consent_column:
        _apply_migration(connection, "a7d3e9c41b52")
    # commit() inside the code under test only releases a savepoint
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer.rollback()
        connection.close()


def test_delete_account_removes_rows_and_enqueues_r2_keys(db, monkeypatch):
    enqueued = MagicMock()
    monkeypatch.setattr(user_service, "enqueue_r2_deletion", enqueued)

    user = User(email="delete-me@example.invalid", hashed_password="x")
    db.add(user)
    db.flush()
    job = Job(
        user_id=user.id,
        status=JobStatus.COMPLETED,
        tool=Tool.PORTRAIT,
        input_image_keys=["uploads/in.png"],
        output={"object_keys": ["generated/out1.png", "generated/out2.png"]},
    )
    failed_job = Job(user_id=user.id, status=JobStatus.FAILED, tool=Tool.PORTRAIT,
                     input_image_keys=["uploads/in.png"])
    db.add_all([job, failed_job])
    db.flush()
    db.add_all([
        TokenTransaction(user_id=user.id, amount=-5, reason=TokenTransactionReason.GENERATION,
                         job_id=job.id, balance_after=0),
        Photo(user_id=user.id, storage_key="uploads/photo.png"),
    ])
    db.commit()
    user_id = user.id

    user_service.delete_account(db, user_id)

    enqueued.assert_called_once_with([
        "generated/out1.png", "generated/out2.png", "uploads/in.png", "uploads/photo.png",
    ])
    for table in ("job", "photo", "tokentransaction"):
        count = db.exec(
            text(f"SELECT count(*) FROM {table} WHERE user_id = :u").bindparams(u=user_id)
        ).one()[0]
        assert count == 0, table
    assert db.get(User, user_id) is None


def test_delete_account_survives_a_broker_failure(db, monkeypatch):
    monkeypatch.setattr(user_service, "enqueue_r2_deletion", MagicMock(side_effect=ConnectionError))
    user = User(email="broker-down@example.invalid", hashed_password="x")
    db.add(user)
    db.flush()
    db.add(Photo(user_id=user.id, storage_key="uploads/photo.png"))
    db.commit()
    user_id = user.id

    user_service.delete_account(db, user_id)

    assert db.get(User, user_id) is None

