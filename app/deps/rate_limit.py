from fastapi import Request, Depends
from starlette.requests import Request as StarletteRequest
from app.services.rate_limiter import check_login_allowed, increment_login_counters


async def login_rate_limit(request: StarletteRequest):
    body = None
    try:
        body = await request.json()
    except Exception:
        body = {}
    username = (body or {}).get("username") or "unknown"
    # get client ip from headers or client
    ip = request.client.host if request.client else "unknown"
    # check current counters
    check_login_allowed(username=username, ip=ip)
    # caller should increment counters on failed attempts
    return {"username": username, "ip": ip}
