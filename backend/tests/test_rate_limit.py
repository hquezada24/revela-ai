import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core import rate_limit
from app.core.auth import get_current_user
from app.core.rate_limit import RateLimit, limit_by_ip, limit_by_user
from app.schemas.user import CurrentUser


class FakeRedis:
    """Runs the hit script's logic in memory; time is moved by hand."""

    def __init__(self):
        self.counts: dict[str, int] = {}
        self.ttls: dict[str, int] = {}

    def eval(self, script, numkeys, key, window):
        self.counts[key] = self.counts.get(key, 0) + 1
        self.ttls.setdefault(key, int(window))
        return [self.counts[key], self.ttls[key]]

    def expire_all(self):
        self.counts.clear()
        self.ttls.clear()


class DownRedis:
    def eval(self, *args):
        raise RedisConnectionError("down")


@pytest.fixture
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(rate_limit, "get_redis", lambda: fake)
    return fake


RULE = RateLimit("test", limit=3, window_seconds=120)


def test_allows_up_to_the_limit_then_refuses(fake_redis):
    for _ in range(3):
        RULE.hit("1.2.3.4")

    with pytest.raises(Exception) as exc:
        RULE.hit("1.2.3.4")
    assert exc.value.status_code == 429
    assert exc.value.headers["Retry-After"] == "120"


def test_identifiers_and_scopes_are_counted_apart(fake_redis):
    other_scope = RateLimit("other", limit=3, window_seconds=120)
    for _ in range(3):
        RULE.hit("a")
    RULE.hit("b")
    other_scope.hit("a")


def test_a_new_window_starts_over(fake_redis):
    for _ in range(3):
        RULE.hit("a")
    fake_redis.expire_all()
    RULE.hit("a")


def test_identifiers_are_not_stored_in_the_clear(fake_redis):
    RULE.hit("ana@example.com")
    (key,) = fake_redis.counts
    assert "ana@example.com" not in key
    assert key.startswith("ratelimit:test:")


def test_lets_requests_through_when_redis_is_down(monkeypatch):
    monkeypatch.setattr(rate_limit, "get_redis", lambda: DownRedis())
    for _ in range(10):
        RULE.hit("a")


def _client(fake_redis):
    app = FastAPI()

    @app.get("/by-ip", dependencies=[limit_by_ip(RULE)])
    def by_ip():
        return {}

    @app.get("/by-user", dependencies=[limit_by_user(RULE)])
    def by_user():
        return {}

    return app


def test_ip_dependency_returns_429_with_retry_after(fake_redis):
    client = TestClient(_client(fake_redis))
    assert [client.get("/by-ip").status_code for _ in range(4)] == [200, 200, 200, 429]
    response = client.get("/by-ip")
    assert response.headers["retry-after"] == "120"
    assert "Demasiadas solicitudes" in response.json()["detail"]


def test_user_dependency_counts_each_user_apart(fake_redis):
    app = _client(fake_redis)
    user = {"id": 1}
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(email="x@y.z", id=user["id"])
    client = TestClient(app)

    assert [client.get("/by-user").status_code for _ in range(4)] == [200, 200, 200, 429]
    user["id"] = 2
    assert client.get("/by-user").status_code == 200


def test_user_dependency_still_requires_sign_in(fake_redis):
    client = TestClient(_client(fake_redis))
    assert client.get("/by-user").status_code == 401
    assert fake_redis.counts == {}


def test_login_is_limited_per_email_across_ips(fake_redis, monkeypatch):
    from app.api.v1.endpoints import auth

    monkeypatch.setattr(auth, "authenticate_user", lambda db, data: None)
    app = FastAPI()
    app.include_router(auth.router, prefix="/auth")
    app.dependency_overrides[auth.get_session] = lambda: None

    statuses = []
    for i in range(rate_limit.LOGIN_PER_EMAIL.limit + 1):
        client = TestClient(app, client=(f"10.0.0.{i}", 1234))
        body = {"email": "Ana@Example.com" if i % 2 else "ana@example.com", "password": "x"}
        statuses.append(client.post("/auth/login", json=body).status_code)

    assert statuses[:-1] == [401] * rate_limit.LOGIN_PER_EMAIL.limit
    assert statuses[-1] == 429


def test_rate_limited_endpoints():
    """Every endpoint that must be limited carries its rule."""
    from fastapi.routing import APIRoute

    from app.api.v1.endpoints import auth, jobs, portraits, uploads, users

    expected = [
        (auth.router, "POST", "/register", rate_limit.REGISTER_PER_IP),
        (auth.router, "POST", "/login", rate_limit.LOGIN_PER_IP),
        (users.router, "DELETE", "/me", rate_limit.DELETE_ACCOUNT_PER_USER),
        (portraits.router, "POST", "/", rate_limit.CREATE_PORTRAIT_PER_USER),
        (uploads.router, "POST", "/", rate_limit.UPLOAD_PRESIGN_PER_USER),
        (jobs.router, "GET", "/{job_id}", rate_limit.GET_JOB_PER_USER),
    ]
    for router, method, path, rule in expected:
        (route,) = [
            r for r in router.routes
            if isinstance(r, APIRoute) and r.path == path and method in r.methods
        ]
        rules = [getattr(d.call, "rate_limit", None) for d in route.dependant.dependencies]
        assert rule in rules, (method, path)
