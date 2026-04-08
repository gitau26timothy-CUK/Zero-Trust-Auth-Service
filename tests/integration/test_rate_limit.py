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


def test_login_rate_limit():
    wait_for_app()
    username = "ratelimit@example.com"
    # Ensure user exists
    r = requests.post(f"{BASE}/auth/login", json={"username": username, "password": "password"})
    assert r.status_code == 200

    # Now attempt repeated failed logins
    max_attempts = 6
    last_status = None
    for i in range(max_attempts):
        r = requests.post(f"{BASE}/auth/login", json={"username": username, "password": "wrongpass"})
        last_status = r.status_code
        if i < 5:
            assert r.status_code == 401
        else:
            # after RATE_LIMIT_LOGIN_ATTEMPTS (default 5), expect 429
            assert r.status_code == 429
    assert last_status == 429
