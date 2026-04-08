import time
import requests
import pyotp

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


def test_device_register_and_mfa_flow():
    wait_for_app()
    username = "device@test.example"
    # create user via login (scaffold creates user if missing)
    r = requests.post(f"{BASE}/auth/login", json={"username": username, "password": "password"})
    assert r.status_code == 200

    # register a device
    r = requests.post(f"{BASE}/device/register", json={"username": username, "name": "Test Device", "fingerprint": "fp"})
    assert r.status_code == 200
    dev = r.json()
    assert "device_id" in dev
    device_id = dev["device_id"]

    # setup TOTP
    r = requests.post(f"{BASE}/mfa/setup", json={"username": username})
    assert r.status_code == 200
    m = r.json()
    assert "secret" in m and "otpauth_url" in m
    secret = m["secret"]

    # verify totp code
    code = pyotp.TOTP(secret).now()
    r = requests.post(f"{BASE}/mfa/verify", json={"username": username, "code": code})
    assert r.status_code == 200
    assert r.json().get("status") == "verified"

    # login with device_id and confirm response contains device_id
    r = requests.post(f"{BASE}/auth/login", json={"username": username, "password": "password", "device_id": device_id})
    assert r.status_code == 200
    j = r.json()
    assert j.get("device_id") == device_id
    refresh = j.get("refresh_token")

    # using refresh without device_id should fail (device-bound)
    r = requests.post(f"{BASE}/auth/refresh", json={"refresh_token": refresh})
    assert r.status_code == 401

    # using refresh with correct device_id should succeed
    r = requests.post(f"{BASE}/auth/refresh", json={"refresh_token": refresh, "device_id": device_id})
    assert r.status_code == 200
