import json
from typing import Any

from flask import current_app
from redis.exceptions import RedisError

from app.extensions import redis_client


class RedisServiceError(Exception):
    """Base domain error raised by RedisService operations."""


class RedisUnavailableError(RedisServiceError):
    """Raised when the Redis backend cannot be reached or fails a command."""


class RedisService:
    """Reusable Redis wrapper for health checks, prefixed cache entries, and sessions."""

    @staticmethod
    def _validate_non_empty(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string")
        return value.strip()

    @classmethod
    def _resolve_ttl(cls, ttl_seconds: int | None, config_key: str, fallback: int) -> int:
        resolved = current_app.config.get(config_key, fallback) if ttl_seconds is None else ttl_seconds
        if isinstance(resolved, bool) or not isinstance(resolved, int) or resolved <= 0:
            raise ValueError("ttl_seconds must be a positive integer")
        return resolved

    @classmethod
    def _execute(cls, operation: str, fn):
        try:
            return fn(redis_client.client)
        except RedisError as exc:
            current_app.logger.exception("Redis operation failed: %s", operation)
            raise RedisUnavailableError("Redis service is unavailable") from exc

    @classmethod
    def build_key(cls, *parts: str) -> str:
        prefix = str(current_app.config.get("REDIS_KEY_PREFIX", "learngraph")).strip() or "learngraph"
        if not parts:
            raise ValueError("At least one key part is required")
        normalized = [cls._validate_non_empty(part, "key part") for part in parts]
        return ":".join([prefix, *normalized])

    @classmethod
    def ping(cls) -> bool:
        try:
            return bool(redis_client.client.ping())
        except (RedisError, RuntimeError):
            current_app.logger.exception("Redis connection check failed")
            return False

    @classmethod
    def get(cls, key: str) -> str | None:
        validated_key = cls._validate_non_empty(key, "key")
        value = cls._execute("get", lambda client: client.get(validated_key))
        if value is None:
            return None
        return value.decode("utf-8") if isinstance(value, bytes) else str(value)

    @classmethod
    def set(cls, key: str, value: str, ttl_seconds: int | None = None) -> bool:
        validated_key = cls._validate_non_empty(key, "key")
        if not isinstance(value, str):
            raise ValueError("value must be a string")
        ttl = cls._resolve_ttl(ttl_seconds, "REDIS_DEFAULT_TTL_SECONDS", 300)
        return bool(cls._execute("set", lambda client: client.set(validated_key, value, ex=ttl)))

    @classmethod
    def delete(cls, *keys: str) -> int:
        if not keys:
            return 0
        validated_keys = [cls._validate_non_empty(key, "key") for key in keys]
        return int(cls._execute("delete", lambda client: client.delete(*validated_keys)))

    @classmethod
    def exists(cls, key: str) -> bool:
        validated_key = cls._validate_non_empty(key, "key")
        return bool(cls._execute("exists", lambda client: client.exists(validated_key)))

    @classmethod
    def ttl(cls, key: str) -> int:
        validated_key = cls._validate_non_empty(key, "key")
        return int(cls._execute("ttl", lambda client: client.ttl(validated_key)))

    @classmethod
    def expire(cls, key: str, ttl_seconds: int) -> bool:
        validated_key = cls._validate_non_empty(key, "key")
        ttl = cls._resolve_ttl(ttl_seconds, "REDIS_DEFAULT_TTL_SECONDS", 300)
        return bool(cls._execute("expire", lambda client: client.expire(validated_key, ttl)))

    @classmethod
    def increment(cls, key: str, amount: int = 1, ttl_seconds: int | None = None) -> int:
        validated_key = cls._validate_non_empty(key, "key")
        if isinstance(amount, bool) or not isinstance(amount, int):
            raise ValueError("amount must be an integer")
        resolved_ttl = (
            None
            if ttl_seconds is None
            else cls._resolve_ttl(ttl_seconds, "REDIS_DEFAULT_TTL_SECONDS", 300)
        )

        def _incr(client):
            new_value = int(client.incrby(validated_key, amount))
            if resolved_ttl is not None and (new_value == amount or int(client.ttl(validated_key)) == -1):
                client.expire(validated_key, resolved_ttl)
            return new_value

        return int(cls._execute("increment", _incr))

    @classmethod
    def set_json(cls, key: str, value: Any, ttl_seconds: int | None = None) -> bool:
        payload = json.dumps(value, ensure_ascii=False)
        return cls.set(key, payload, ttl_seconds=ttl_seconds)

    @classmethod
    def get_json(cls, key: str) -> Any | None:
        raw = cls.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            current_app.logger.warning("Invalid JSON payload read from Redis cache")
            raise RedisServiceError("Stored cache value is not valid JSON") from exc

    @classmethod
    def set_cache(
        cls,
        namespace: str,
        identifier: str,
        value: Any,
        ttl_seconds: int | None = None,
    ) -> bool:
        cache_key = cls.build_key("cache", namespace, identifier)
        return cls.set_json(cache_key, value, ttl_seconds=ttl_seconds)

    @classmethod
    def get_cache(cls, namespace: str, identifier: str) -> Any | None:
        cache_key = cls.build_key("cache", namespace, identifier)
        return cls.get_json(cache_key)

    @classmethod
    def delete_cache(cls, namespace: str, identifier: str) -> int:
        cache_key = cls.build_key("cache", namespace, identifier)
        return cls.delete(cache_key)

    @classmethod
    def set_session(
        cls,
        session_id: str,
        payload: dict[str, Any],
        ttl_seconds: int | None = None,
    ) -> bool:
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dictionary")
        session_key = cls.build_key("session", session_id)
        ttl = cls._resolve_ttl(ttl_seconds, "REDIS_SESSION_TTL_SECONDS", 604800)
        return cls.set_json(session_key, payload, ttl_seconds=ttl)

    @classmethod
    def get_session(cls, session_id: str) -> dict[str, Any] | None:
        session_key = cls.build_key("session", session_id)
        data = cls.get_json(session_key)
        if data is None:
            return None
        if not isinstance(data, dict):
            raise RedisServiceError("Stored session payload is not a JSON object")
        return data

    @classmethod
    def touch_session(cls, session_id: str, ttl_seconds: int | None = None) -> bool:
        session_key = cls.build_key("session", session_id)
        ttl = cls._resolve_ttl(ttl_seconds, "REDIS_SESSION_TTL_SECONDS", 604800)
        return cls.expire(session_key, ttl)

    @classmethod
    def delete_session(cls, session_id: str) -> int:
        session_key = cls.build_key("session", session_id)
        return cls.delete(session_key)
