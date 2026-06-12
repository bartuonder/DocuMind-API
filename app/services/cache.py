import hashlib
import json

from redis import Redis

from app.core.config import get_settings
from app.core.redis_client import get_redis


class QueryCache:
    def __init__(self, redis: Redis, ttl_seconds: int) -> None:
        self.redis = redis
        self.ttl_seconds = ttl_seconds

    @staticmethod
    def build_key(question: str, top_k: int) -> str:
        normalized = " ".join(question.lower().split())
        digest = hashlib.sha256(f"{normalized}:{top_k}".encode()).hexdigest()
        return f"query_cache:{digest}"

    def get(self, question: str, top_k: int) -> dict | None:
        raw = self.redis.get(self.build_key(question, top_k))
        return json.loads(raw) if raw else None

    def set(self, question: str, top_k: int, payload: dict) -> None:
        self.redis.set(self.build_key(question, top_k), json.dumps(payload), ex=self.ttl_seconds)


def get_query_cache() -> QueryCache:
    return QueryCache(redis=get_redis(), ttl_seconds=get_settings().query_cache_ttl_seconds)
