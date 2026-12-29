from types import SimpleNamespace
from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.v1.endpoints import uploads
from app.core.auth import get_current_user
from app.core.uploads import MAX_UPLOAD_BYTES, is_user_upload_key
from app.db.database import get_session
from app.main import app
from app.schemas.generation_jobs import JobCreate
from app.schemas.presigned_url import InputData
from app.schemas.user import CurrentUser
from app.services import portrait_service
from app.services.r2_storage_service import R2StorageService

UUID = "3f2b8c1e-9d4a-4b7e-8f21-0c5d6e7a8b9c"


@pytest.fixture
def storage(monkeypatch):
    monkeypatch.setenv("R2_BUCKET_NAME", "test-bucket")
    monkeypatch.setenv("R2_ENDPOINT", "https://r2.example.invalid")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "test")
    return R2StorageService()


def _signed_headers(url: str) -> list[str]:
    return parse_qs(urlparse(url).query)["X-Amz-SignedHeaders"][0].split(";")


# ---------------------------------------------------------------------------
# Key shape and ownership
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("key, owned", [
    (f"uploads/7/2026/12/28/{UUID}.png", True),
    (f"uploads/7/2026/12/28/{UUID}.webp", True),
    (f"uploads/8/2026/12/28/{UUID}.png", False),       # another user
    (f"uploads/77/2026/12/28/{UUID}.png", False),      # 7 is a prefix of 77
    (f"uploads/2026/12/28/{UUID}.png", False),         # old keys without owner
    (f"uploads/7/../8/2026/12/28/{UUID}.png", False),  # dot segments
    (f"uploads/7/2026/12/28/{UUID}.html", False),
    (f"generated/7/2026/12/28/{UUID}.png", False),
])
def test_only_this_users_upload_keys_are_accepted(key, owned):
    assert is_user_upload_key(7, key) is owned


def test_presigned_key_belongs_to_the_user_and_signs_type_and_size(storage):
    result = storage.create_presigned_upload_url(user_id=7, content_type="image/webp", content_length=12345)

    assert is_user_upload_key(7, result["object_key"])
    assert result["object_key"].endswith(".webp")
    # R2 rejects a PUT whose headers do not match the signed ones
    assert {"content-length", "content-type"} <= set(_signed_headers(result["upload_url"]))


# ---------------------------------------------------------------------------
# Presign request validation
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("payload", [
    {"content_type": "text/html", "content_length": 10},
    {"content_type": "image/svg+xml", "content_length": 10},
    {"content_type": "image/png", "content_length": 0},
    {"content_type": "image/png", "content_length": MAX_UPLOAD_BYTES + 1},
    {"content_type": "image/png"},  # size is required
])
def test_presign_request_rejects_bad_type_or_size(payload):
    with pytest.raises(ValidationError):
        InputData.model_validate(payload)


def test_presign_request_accepts_the_maximum_size():
    assert InputData.model_validate({"content_type": "image/jpeg", "content_length": MAX_UPLOAD_BYTES})


# ---------------------------------------------------------------------------
# create_portrait never touches a photo that is not the user's
# ---------------------------------------------------------------------------
def _job(keys):
    return JobCreate.model_validate({
        "input_data": {"style": "studio", "aspect": "3:4"},
        "tool": "portrait",
        "input_image_keys": keys,
        "image_rights_confirmed": True,
    })


@pytest.mark.parametrize("keys, code", [
    ([f"uploads/8/2026/12/28/{UUID}.png"], 404),
    ([f"uploads/7/2026/12/28/{UUID}.png", f"uploads/8/2026/12/28/{UUID}.png"], 404),
    ([], 400),
])
def test_create_portrait_rejects_keys_the_user_does_not_own(keys, code):
    db, storage = MagicMock(), MagicMock()
    with pytest.raises(HTTPException) as exc:
        portrait_service.create_portrait(db, 7, _job(keys), storage)

    assert exc.value.status_code == code
    storage.read_object.assert_not_called()
    db.add.assert_not_called()


def test_create_portrait_validates_the_users_own_key(monkeypatch):
    validate = MagicMock(side_effect=HTTPException(status_code=400, detail="stop here"))
    monkeypatch.setattr(portrait_service, "validate_image_file", validate)
    key = f"uploads/7/2026/12/28/{UUID}.png"

    with pytest.raises(HTTPException):
        portrait_service.create_portrait(MagicMock(), 7, _job([key]), MagicMock())

    assert validate.call_args.args[1] == key


# ---------------------------------------------------------------------------
# POST /api/v1/uploads/presign/
# ---------------------------------------------------------------------------
@pytest.fixture
def client(storage):
    db = MagicMock()
    db.exec.return_value.first.return_value = SimpleNamespace(id=7)
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(id=7, email="u@example.invalid")
    app.dependency_overrides[get_session] = lambda: db
    app.dependency_overrides[uploads.get_r2_service] = lambda: storage
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_presign_endpoint_issues_a_url_for_the_current_user(client):
    response = client.post("/api/v1/uploads/presign/", json={
        "filename": "../../evil.html", "content_type": "image/png", "content_length": 2048,
    })

    assert response.status_code == 200
    body = response.json()
    assert is_user_upload_key(7, body["object_key"])  # filename is ignored
    assert "content-length" in _signed_headers(body["upload_url"])


def test_presign_endpoint_rejects_files_over_the_limit(client):
    response = client.post("/api/v1/uploads/presign/", json={
        "filename": "big.png", "content_type": "image/png", "content_length": MAX_UPLOAD_BYTES + 1,
    })
    assert response.status_code == 422
