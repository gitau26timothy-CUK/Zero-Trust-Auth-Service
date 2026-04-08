from fastapi import APIRouter
from fastapi import Request

router = APIRouter()


@router.get("/.well-known/openid-configuration")
def openid_config(request: Request):
    host = str(request.base_url).rstrip("/")
    return {
        "issuer": host,
        "jwks_uri": f"{host}/jwks.json",
        "authorization_endpoint": f"{host}/oauth/authorize",
        "token_endpoint": f"{host}/auth/refresh",
        "userinfo_endpoint": f"{host}/userinfo",
    }
