from redis.exceptions import ConnectionError as RedisConnectionError

from app import create_app


class _HealthyRedis:
    def ping(self):
        return True


class _UnhealthyRedis:
    def ping(self):
        raise RedisConnectionError("connection refused")


def _make_app(tmp_path, redis_client=None):
    return create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'health.db').as_posix()}",
        "SECRET_KEY": "s" * 40,
        "JWT_SECRET_KEY": "j" * 40,
        "OTP_HMAC_KEY": "o" * 40,
        "REDIS_CLIENT": redis_client or _HealthyRedis(),
    }, log_startup=False)


def test_health_and_database_endpoints(tmp_path):
    app = _make_app(tmp_path)
    with app.test_client() as client:
        health = client.get("/api/v1/health")
        db_health = client.get("/api/v1/health/database")

    assert health.status_code == 200
    assert set(health.json) == {"success", "code", "message", "data", "errors", "meta"}
    assert health.json["success"] is True
    assert health.json["code"] == "SUCCESS"
    assert health.json["data"]["status"] == "healthy"

    assert db_health.status_code == 200
    assert set(db_health.json) == {"success", "code", "message", "data", "errors", "meta"}
    assert db_health.json["success"] is True
    assert db_health.json["data"] == {"connected": True}


def test_redis_health_endpoint_connected_and_unavailable(tmp_path):
    healthy_app = _make_app(tmp_path, redis_client=_HealthyRedis())
    with healthy_app.test_client() as client:
        ok = client.get("/api/v1/health/redis")
        spec = client.get("/apispec_1.json")

    assert ok.status_code == 200
    assert set(ok.json) == {"success", "code", "message", "data", "errors", "meta"}
    assert ok.json == {
        "success": True,
        "code": "SUCCESS",
        "message": "Redis connection is successful",
        "data": {"connected": True},
        "errors": None,
        "meta": None,
    }
    assert spec.status_code == 200
    assert "/api/v1/health/redis" in spec.json["paths"]

    unhealthy_app = _make_app(tmp_path, redis_client=_UnhealthyRedis())
    with unhealthy_app.test_client() as client:
        fail = client.get("/api/v1/health/redis")

    assert fail.status_code == 503
    assert set(fail.json) == {"success", "code", "message", "data", "errors", "meta"}
    assert fail.json == {
        "success": False,
        "code": "REDIS_UNAVAILABLE",
        "message": "Redis connection is unavailable",
        "data": None,
        "errors": None,
        "meta": None,
    }
