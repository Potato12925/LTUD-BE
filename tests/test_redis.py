"""Unit tests and optional live Docker Redis verification tests."""
import os
import uuid

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app import create_app
from app.extensions import redis_client
from app.services.redis_service import (
    RedisService,
    RedisServiceError,
    RedisUnavailableError,
)


class FakeRedis:
    """Minimal in-memory Redis double for unit tests."""

    def __init__(self, fail_ping=False, fail_commands=False):
        self.store = {}
        self.ttls = {}
        self.fail_ping = fail_ping
        self.fail_commands = fail_commands

    def _guard(self):
        if self.fail_commands:
            raise RedisConnectionError("simulated redis outage")

    def ping(self):
        if self.fail_ping or self.fail_commands:
            raise RedisConnectionError("simulated redis outage")
        return True

    def get(self, key):
        self._guard()
        return self.store.get(key)

    def set(self, key, value, ex=None):
        self._guard()
        self.store[key] = value
        if ex is not None:
            self.ttls[key] = int(ex)
        else:
            self.ttls.pop(key, None)
        return True

    def delete(self, *keys):
        self._guard()
        removed = 0
        for key in keys:
            if key in self.store:
                del self.store[key]
                self.ttls.pop(key, None)
                removed += 1
        return removed

    def exists(self, key):
        self._guard()
        return 1 if key in self.store else 0

    def ttl(self, key):
        self._guard()
        if key not in self.store:
            return -2
        return self.ttls.get(key, -1)

    def expire(self, key, seconds):
        self._guard()
        if key not in self.store:
            return False
        self.ttls[key] = int(seconds)
        return True

    def incrby(self, key, amount):
        self._guard()
        current = int(self.store.get(key, "0"))
        new_value = current + amount
        self.store[key] = str(new_value)
        return new_value


def _make_app(tmp_path, fake_redis=None, extra_config=None, log_startup=False):
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'redis.db').as_posix()}",
        "SECRET_KEY": "s" * 40,
        "JWT_SECRET_KEY": "j" * 40,
        "OTP_HMAC_KEY": "o" * 40,
        "REDIS_KEY_PREFIX": "learngraph-test",
        "REDIS_DEFAULT_TTL_SECONDS": 120,
        "REDIS_SESSION_TTL_SECONDS": 3600,
    }
    if fake_redis is not None:
        config["REDIS_CLIENT"] = fake_redis
    if extra_config:
        config.update(extra_config)
    return create_app(config, log_startup=log_startup)


def test_redis_extension_builds_client_from_host_and_url(tmp_path):
    host_app = _make_app(
        tmp_path,
        extra_config={
            "REDIS_URL": "",
            "REDIS_HOST": "127.0.0.1",
            "REDIS_PORT": 6380,
            "REDIS_DB": 2,
            "REDIS_PASSWORD": "secret-password",
        },
    )
    with host_app.app_context():
        kwargs = redis_client.client.connection_pool.connection_kwargs
        assert kwargs["host"] == "127.0.0.1"
        assert kwargs["port"] == 6380
        assert kwargs["db"] == 2
        assert kwargs["password"] == "secret-password"
        assert kwargs["decode_responses"] is True

    url_app = _make_app(
        tmp_path,
        extra_config={"REDIS_URL": "redis://:url-secret@127.0.0.1:6381/4"},
    )
    with url_app.app_context():
        kwargs = redis_client.client.connection_pool.connection_kwargs
        assert kwargs["host"] == "127.0.0.1"
        assert kwargs["port"] == 6381
        assert kwargs["db"] == 4
        assert kwargs["password"] == "url-secret"


def test_redis_service_basic_read_write_ttl_and_increment(tmp_path):
    fake = FakeRedis()
    app = _make_app(tmp_path, fake_redis=fake)

    with app.app_context():
        assert RedisService.ping() is True
        assert RedisService.build_key("cache", "subject", "42") == "learngraph-test:cache:subject:42"

        assert RedisService.set("plain:key", "hello") is True
        assert RedisService.exists("plain:key") is True
        assert RedisService.get("plain:key") == "hello"
        assert RedisService.ttl("plain:key") == 120

        assert RedisService.expire("plain:key", 45) is True
        assert RedisService.ttl("plain:key") == 45

        assert RedisService.increment("counter:key", amount=2, ttl_seconds=90) == 2
        assert RedisService.increment("counter:key", amount=3, ttl_seconds=90) == 5
        assert RedisService.ttl("counter:key") == 90

        assert RedisService.delete("plain:key", "counter:key", "missing:key") == 2
        assert RedisService.get("plain:key") is None


def test_redis_service_cache_and_session_helpers(tmp_path):
    fake = FakeRedis()
    app = _make_app(tmp_path, fake_redis=fake)

    with app.app_context():
        payload = {"user_id": "u-1", "roles": ["student"], "name": "Nguyễn Văn A"}
        assert RedisService.set_cache("profile", "u-1", payload) is True
        assert RedisService.get_cache("profile", "u-1") == payload
        assert RedisService.ttl("learngraph-test:cache:profile:u-1") == 120
        assert RedisService.delete_cache("profile", "u-1") == 1
        assert RedisService.get_cache("profile", "u-1") is None

        session_data = {"user_id": "u-1", "auth_version": 2}
        assert RedisService.set_session("sess-1", session_data) is True
        assert RedisService.get_session("sess-1") == session_data
        assert RedisService.ttl("learngraph-test:session:sess-1") == 3600
        assert RedisService.touch_session("sess-1", ttl_seconds=7200) is True
        assert RedisService.ttl("learngraph-test:session:sess-1") == 7200
        assert RedisService.delete_session("sess-1") == 1
        assert RedisService.get_session("sess-1") is None


def test_redis_service_validation_and_error_handling(tmp_path):
    fake = FakeRedis()
    app = _make_app(tmp_path, fake_redis=fake)

    with app.app_context():
        with pytest.raises(ValueError):
            RedisService.set("", "value")
        with pytest.raises(ValueError):
            RedisService.set("key", 123)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            RedisService.set("key", "value", ttl_seconds=0)
        with pytest.raises(ValueError):
            RedisService.set_session("sess", ["not-a-dict"])  # type: ignore[arg-type]

        RedisService.set("corrupt:json", "{bad json")
        with pytest.raises(RedisServiceError):
            RedisService.get_json("corrupt:json")

        RedisService.set_json("list:json", ["not-an-object"])
        RedisService.set("learngraph-test:session:bad", '["not-an-object"]')
        with pytest.raises(RedisServiceError):
            RedisService.get_session("bad")

    outage_app = _make_app(tmp_path, fake_redis=FakeRedis(fail_commands=True))
    with outage_app.app_context():
        assert RedisService.ping() is False
        with pytest.raises(RedisUnavailableError):
            RedisService.get("any:key")
        with pytest.raises(RedisUnavailableError):
            RedisService.set("any:key", "val")


def test_startup_logging_reports_redis_status_without_secrets(tmp_path, capsys):
    app = _make_app(
        tmp_path,
        fake_redis=FakeRedis(fail_ping=True),
        extra_config={
            "TESTING": False,
            "REDIS_PASSWORD": "super-secret-redis-password",
            "REDIS_URL": "redis://:super-secret-redis-password@127.0.0.1:6379/0",
            "LOG_LEVEL": "INFO",
        },
        log_startup=True,
    )
    assert app is not None
    err = capsys.readouterr().err
    assert "Redis connection: unavailable" in err
    assert "super-secret-redis-password" not in err


@pytest.mark.skipif(not os.getenv("TEST_REDIS_URL"), reason="Live Redis test URL not set")
def test_live_docker_redis_connectivity_and_rw(tmp_path):
    app = _make_app(
        tmp_path,
        extra_config={
            "REDIS_URL": os.environ["TEST_REDIS_URL"],
            "REDIS_DEFAULT_TTL_SECONDS": 30,
        },
    )
    key_id = uuid.uuid4().hex
    try:
        with app.test_client() as client:
            response = client.get("/api/v1/health/redis")
            assert response.status_code == 200
            assert response.json["data"] == {"connected": True}

        with app.app_context():
            assert RedisService.set_cache("smoke", key_id, {"ok": True}, ttl_seconds=30) is True
            assert RedisService.get_cache("smoke", key_id) == {"ok": True}
            assert 0 < RedisService.ttl(RedisService.build_key("cache", "smoke", key_id)) <= 30
            assert RedisService.set_session(key_id, {"user": "probe"}, ttl_seconds=30) is True
            assert RedisService.get_session(key_id) == {"user": "probe"}
    finally:
        with app.app_context():
            RedisService.delete_cache("smoke", key_id)
            RedisService.delete_session(key_id)
