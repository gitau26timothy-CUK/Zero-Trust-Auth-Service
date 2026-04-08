import pickle
import redis
from app.config import REDIS_URL
_redis = redis.from_url(REDIS_URL)
try:
    _redis.ping()
except Exception as e:
    raise RuntimeError(f"Unable to connect to Redis at {REDIS_URL}: {e}")


def get_redis():
    return _redis


def store_state(key: str, state_obj, ttl: int = 600):
    r = get_redis()
    if not r:
        raise RuntimeError("Redis client is not available; ensure REDIS_URL is set and Redis is reachable")
    data = pickle.dumps(state_obj)
    r.set(key, data, ex=ttl)
    return True


def pop_state(key: str):
    r = get_redis()
    if not r:
        raise RuntimeError("Redis client is not available; ensure REDIS_URL is set and Redis is reachable")
    data = r.get(key)
    if data is None:
        return None
    r.delete(key)
    return pickle.loads(data)


# in-memory fallback store
_IN_MEMORY = {}
