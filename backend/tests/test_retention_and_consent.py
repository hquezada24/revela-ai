from unittest.mock import MagicMock

import pytest
from botocore.stub import Stubber
from pydantic import ValidationError

from app.core.retention import GENERATED_RETENTION_DAYS, UPLOAD_RETENTION_DAYS
from app.schemas.generation_jobs import JobCreate
from app.services.r2_storage_service import R2StorageService
from app.tasks import storage_tasks
from scripts import configure_r2_lifecycle as lifecycle


# ---------------------------------------------------------------------------
# Consent: "I have the right to use this photo"
# ---------------------------------------------------------------------------
JOB = {
    "input_data": {"style": "studio", "aspect": "3:4"},
    "tool": "portrait",
    "input_image_keys": ["uploads/2026/12/27/a.png"],
}


@pytest.mark.parametrize("payload", [JOB, {**JOB, "image_rights_confirmed": False}])
def test_job_without_image_rights_consent_is_rejected(payload):
    with pytest.raises(ValidationError):
        JobCreate.model_validate(payload)


def test_job_with_image_rights_consent_is_accepted():
    assert JobCreate.model_validate({**JOB, "image_rights_confirmed": True}).image_rights_confirmed


# ---------------------------------------------------------------------------
# Uploaded photos are deleted once the job is done
# ---------------------------------------------------------------------------
def test_discard_input_images_enqueues_deletion(monkeypatch):
    enqueue = MagicMock()
    monkeypatch.setattr(storage_tasks, "enqueue_r2_deletion", enqueue)
    storage_tasks.discard_input_images(["uploads/a.png"])
    enqueue.assert_called_once_with(["uploads/a.png"])


def test_discard_input_images_never_fails_the_job(monkeypatch):
    monkeypatch.setattr(storage_tasks, "enqueue_r2_deletion", MagicMock(side_effect=ConnectionError))
    monkeypatch.setattr(storage_tasks.sentry_sdk, "capture_exception", MagicMock())
    storage_tasks.discard_input_images(["uploads/a.png"])  # does not raise


# ---------------------------------------------------------------------------
# R2 lifecycle rules
# ---------------------------------------------------------------------------
@pytest.fixture
def storage(monkeypatch):
    monkeypatch.setenv("R2_BUCKET_NAME", "test-bucket")
    monkeypatch.setenv("R2_ENDPOINT", "https://r2.example.invalid")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "test")
    return R2StorageService()


MULTIPART_RULE = {
    "ID": "Default Multipart Abort Rule",
    "Filter": {"Prefix": ""},
    "Status": "Enabled",
    "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7},
}


def _expiration_by_prefix(rules):
    return {r["Filter"]["Prefix"]: r["Expiration"]["Days"] for r in rules if "Expiration" in r}


def test_apply_keeps_foreign_rules_and_replaces_ours(storage):
    stale = {**lifecycle.retention_rules()[0], "Expiration": {"Days": 99}}
    expected_rules = [MULTIPART_RULE, *lifecycle.retention_rules()]
    with Stubber(storage.client) as stubber:
        stubber.add_response("get_bucket_lifecycle_configuration",
                             {"Rules": [MULTIPART_RULE, stale]}, {"Bucket": "test-bucket"})
        stubber.add_response("put_bucket_lifecycle_configuration", {},
                             {"Bucket": "test-bucket", "LifecycleConfiguration": {"Rules": expected_rules}})

        rules = lifecycle.configure(storage, apply=True)
        stubber.assert_no_pending_responses()

    assert rules == expected_rules
    assert _expiration_by_prefix(rules) == {
        "uploads/": UPLOAD_RETENTION_DAYS,
        "generated/": GENERATED_RETENTION_DAYS,
    }


def test_dry_run_on_bucket_without_rules_writes_nothing(storage):
    with Stubber(storage.client) as stubber:
        stubber.add_client_error("get_bucket_lifecycle_configuration",
                                 service_error_code="NoSuchLifecycleConfiguration")
        # No put_bucket_lifecycle_configuration response queued: a write would fail
        rules = lifecycle.configure(storage, apply=False)
        stubber.assert_no_pending_responses()

    assert rules == lifecycle.retention_rules()
