from types import SimpleNamespace
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core import rate_limit, sessions
from app.core.auth import get_current_user
from app.core.sessions import IDLE_TTL, MAX_AGE
from app.schemas.user import CurrentUser


class FakeRedis:
    """The few Redis commands sessions use, with expiry on a hand-moved clock."""

    def __init__(self):
        self.now = 1_000_000
        self.data: dict[str, object] = {}
        self.expires_at: dict[str, int] = {}

    # -- expiry -------------------------------------------------------------
    def _alive(self, key):
        if key in self.expires_at and self.expires_at[key] <= self.now:
            self.data.pop(key, None)
            self.expires_at.pop(key, None)
        return key in self.data

    def expire(self, key, seconds):
        if self._alive(key):
            self.expires_at[key] = self.now + int(seconds)

    def ttl(self, key):
        return self.expires_at[key] - self.now if self._alive(key) else -2

    def exists(self, key):
        return int(self._alive(key))

    def delete(self, *keys):
        for key in keys:
            self.data.pop(key, None)
            self.expires_at.pop(key, None)

    # -- hashes and sets (values come back as str, like decode_responses) ---
    def hset(self, key, mapping):
        self._alive(key)
        self.data.setdefault(key, {}).update({k: str(v) for k, v in mapping.items()})

    def hgetall(self, key):
        return dict(self.data[key]) if self._alive(key) else {}

    def hget(self, key, field):
        return self.hgetall(key).get(field)

    def sadd(self, key, *members):
        self._alive(key)
        self.data.setdefault(key, set()).update(members)

    def srem(self, key, *members):
        if self._alive(key):
            self.data[key].difference_update(members)

    def smembers(self, key):
        return set(self.data[key]) if self._alive(key) else set()

    def pipeline(self):
        return _Pipeline(self)


class _Pipeline:
    def __init__(self, redis):
        self.redis = redis
        self.calls = []

    def __getattr__(self, name):
        def queue(*args, **kwargs):
            self.calls.append((name, args, kwargs))
        return queue

    def execute(self):
        return [getattr(self.redis, n)(*a, **k) for n, a, k in self.calls]


class DownRedis:
    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise RedisConnectionError("down")
        return fail


@pytest.fixture
def redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(sessions, "get_redis", lambda: fake)
    monkeypatch.setattr(sessions, "_now", lambda: fake.now)
    # Rate limits are tested elsewhere: let these requests through
    monkeypatch.setattr(rate_limit, "get_redis", lambda: DownRedis())
    return fake


DAY = 24 * 60 * 60


# ---------------------------------------------------------------------------
# The store
# ---------------------------------------------------------------------------

def test_a_new_session_names_its_user(redis):
    session_id = sessions.create_session(7, "ana@example.com")

    session = sessions.get_session(session_id)
    assert (session.user_id, session.email) == (7, "ana@example.com")


def test_redis_holds_only_a_hash_of_the_id(redis):
    session_id = sessions.create_session(7, "ana@example.com")

    assert not any(session_id in key for key in redis.data)
    assert sessions.get_session("not-a-session") is None


def test_ends_after_a_week_without_use(redis):
    session_id = sessions.create_session(7, "ana@example.com")

    redis.now += IDLE_TTL + 1
    assert sessions.get_session(session_id) is None


def test_each_use_moves_the_idle_deadline(redis):
    session_id = sessions.create_session(7, "ana@example.com")

    for _ in range(4):  # 24 days in all, never 7 in a row unused
        redis.now += 6 * DAY
        assert sessions.get_session(session_id) is not None


def test_ends_30_days_after_login_even_in_daily_use(redis):
    session_id = sessions.create_session(7, "ana@example.com")

    for _ in range(29):
        redis.now += DAY
        assert sessions.get_session(session_id) is not None
    # Renewals near the end are cut to what is left of the 30 days
    key = sessions._session_key(sessions._digest(session_id))
    assert redis.ttl(key) == DAY

    redis.now += DAY
    assert sessions.get_session(session_id) is None


def test_logout_ends_only_that_session(redis):
    laptop = sessions.create_session(7, "ana@example.com")
    phone = sessions.create_session(7, "ana@example.com")

    sessions.delete_session(laptop)

    assert sessions.get_session(laptop) is None
    assert sessions.get_session(phone) is not None
    assert redis.smembers("user_sessions:7") == {sessions._digest(phone)}


def test_ending_a_users_sessions_leaves_other_users_signed_in(redis):
    ana = [sessions.create_session(7, "ana@example.com") for _ in range(3)]
    bob = sessions.create_session(8, "bob@example.com")

    sessions.delete_user_sessions(7)

    assert all(sessions.get_session(s) is None for s in ana)
    assert sessions.get_session(bob) is not None


def test_login_drops_expired_sessions_from_the_index(redis):
    old = sessions.create_session(7, "ana@example.com")
    redis.now += IDLE_TTL + 1
    new = sessions.create_session(7, "ana@example.com")

    assert sessions._digest(old) not in redis.smembers("user_sessions:7")
    assert sessions._digest(new) in redis.smembers("user_sessions:7")


def test_redis_down_refuses_instead_of_letting_through(monkeypatch):
    monkeypatch.setattr(sessions, "get_redis", lambda: DownRedis())

    for call in (lambda: sessions.create_session(7, "a@b.c"), lambda: sessions.get_session("x")):
        with pytest.raises(HTTPException) as exc:
            call()
        assert exc.value.status_code == 503


# ---------------------------------------------------------------------------
# Through the API
# ---------------------------------------------------------------------------

ANA = SimpleNamespace(id=7, email="ana@example.com", hashed_password="hash")


@pytest.fixture
def client(redis, monkeypatch):
    from app.api.v1.endpoints import auth, users
    from app.services import user_service

    monkeypatch.setattr(auth, "authenticate_user", lambda db, data: ANA if data.password == "ok" else None)
    monkeypatch.setattr(users, "get_user_by_email", lambda db, email: ANA)
    monkeypatch.setattr(users, "verify_password", lambda hashed, password: password == "ok")
    monkeypatch.setattr(user_service, "delete_account", lambda db, user_id: None)

    app = FastAPI()
    app.include_router(auth.router, prefix="/auth")
    app.include_router(users.router, prefix="/users")

    @app.get("/whoami")
    def whoami(user: Annotated[CurrentUser, Depends(get_current_user)]):
        return {"id": user.id}

    app.dependency_overrides[auth.get_session] = lambda: None
    # Secure cookies are only sent over https
    return TestClient(app, base_url="https://testserver")


def _login(client):
    response = client.post("/auth/login", json={"email": ANA.email, "password": "ok"})
    assert response.status_code == 200
    return response


def test_login_sets_an_httponly_session_cookie(client):
    cookie = _login(client).headers["set-cookie"]

    assert cookie.startswith("session_id=")
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert f"Max-Age={MAX_AGE}" in cookie
    assert client.get("/whoami").json() == {"id": ANA.id}


def test_wrong_password_starts_no_session(client, redis):
    response = client.post("/auth/login", json={"email": ANA.email, "password": "no"})

    assert response.status_code == 401
    assert "set-cookie" not in response.headers
    assert redis.data == {}


def test_without_a_cookie_is_401(client):
    assert client.get("/whoami").status_code == 401


def test_logout_ends_the_session_on_the_server(client):
    _login(client)
    session_id = client.cookies["session_id"]

    client.post("/auth/logout")

    assert "session_id" not in client.cookies
    # A copy of the cookie kept from before is no good either
    client.cookies.set("session_id", session_id)
    assert client.get("/whoami").status_code == 401


def test_logging_in_again_ends_the_previous_session(client):
    _login(client)
    first = client.cookies["session_id"]
    _login(client)

    assert client.cookies["session_id"] != first
    assert sessions.get_session(first) is None


def test_account_deletion_signs_out_every_device(client):
    phone = sessions.create_session(ANA.id, ANA.email)
    _login(client)

    response = client.request("DELETE", "/users/me", json={"password": "ok"})

    assert response.status_code == 204
    assert sessions.get_session(phone) is None
    assert client.get("/whoami").status_code == 401
