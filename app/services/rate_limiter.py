from fastapi import HTTPException
from starlette.requests import Request
from app.services.redis_client import get_redis
from app.config import RATE_LIMIT_LOGIN_ATTEMPTS, RATE_LIMIT_WINDOW_SECONDS, RATE_LIMIT_IP
import time


def _redis() -> object:
    return get_redis()


def _key_for_username(username: str) -> str:
    return f"rl:login:username:{username}"


def _key_for_ip(ip: str) -> str:
    return f"rl:ip:{ip}"


def incr_with_expire(r, key: str, window: int) -> int:
    # INCR and set EXPIRE if new
    val = r.incr(key)
    if val == 1:
        r.expire(key, window)
    return int(val)


def check_login_allowed(username: str, ip: str) -> None:
    r = _redis()
    if not r:
        raise HTTPException(status_code=503, detail="rate limiter unavailable")
    # per-username limit
    ukey = _key_for_username(username)
    ucount = int(r.get(ukey) or 0)
    if ucount >= RATE_LIMIT_LOGIN_ATTEMPTS:
        raise HTTPException(status_code=429, detail="too many login attempts, try later")
    # per-ip limit (simple threshold)
    ipkey = _key_for_ip(ip)
    ipcount = int(r.get(ipkey) or 0)
    if ipcount >= RATE_LIMIT_IP:
        raise HTTPException(status_code=429, detail="too many requests from this IP")


def increment_login_counters(username: str, ip: str) -> None:
    r = _redis()
    if not r:
        return
    incr_with_expire(r, _key_for_username(username), RATE_LIMIT_WINDOW_SECONDS)
    incr_with_expire(r, _key_for_ip(ip), RATE_LIMIT_WINDOW_SECONDS)

*** End Patch