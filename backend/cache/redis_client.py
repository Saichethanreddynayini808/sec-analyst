import json
import redis
from backend.config import settings

_client = None

def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            decode_responses=True
        )
    return _client

def cache_get(key: str) -> dict | None:
    client = get_redis()
    try:
        value = client.get(key)
        if value:
            return json.loads(value)
    except Exception as e:
        print(f"Redis get error: {e}")
    return None

def cache_set(key: str, value: dict, ttl: int = None) -> None:
    client = get_redis()
    try:
        ttl = ttl or settings.redis_ttl_seconds
        client.setex(key, ttl, json.dumps(value))
    except Exception as e:
        print(f"Redis set error: {e}")

def cache_key_filing(ticker: str, filing_type: str, year: int) -> str:
    return f"sec_filing:{ticker.upper()}:{filing_type}:{year}"