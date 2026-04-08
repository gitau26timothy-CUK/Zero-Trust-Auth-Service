import time
import requests

BASE = "http://localhost:8000"


def wait_for_app(timeout=60):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = requests.get(f"{BASE}/health", timeout=2)
            if r.status_code == 200 and r.json().get("status") == "ok":
                return True
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError("App did not become healthy in time")


def test_auth_login_refresh_logout_flow():
    wait_for_app()
    username = "integ@example.com"
    # Login (will create user with password 'password' per scaffold)
    r = requests.post(f"{BASE}/auth/login", json={"username": username, "password": "password"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert "access_token" in j and "refresh_token" in j
    access = j["access_token"]
    refresh = j["refresh_token"]

    # JWKS available
    r = requests.get(f"{BASE}/jwks.json")
    assert r.status_code == 200
    assert "keys" in r.json()

    # OpenID config
    r = requests.get(f"{BASE}/.well-known/openid-configuration")
    assert r.status_code == 200
    cfg = r.json()
    assert "jwks_uri" in cfg

    # Use refresh to rotate
    r = requests.post(f"{BASE}/auth/refresh", json={"refresh_token": refresh})
    assert r.status_code == 200, r.text
    new = r.json()
    assert "access_token" in new and "refresh_token" in new

    # Old refresh should now be revoked
    r = requests.post(f"{BASE}/auth/refresh", json={"refresh_token": refresh})
    assert r.status_code == 401

    # Logout new refresh
    r = requests.post(f"{BASE}/auth/logout", json={"refresh_token": new["refresh_token"]})
    assert r.status_code == 200

    # Using the same refresh after logout should be revoked
    r = requests.post(f"{BASE}/auth/refresh", json={"refresh_token": new["refresh_token"]})
    assert r.status_code == 401
