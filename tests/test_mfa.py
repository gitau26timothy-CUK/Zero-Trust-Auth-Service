def test_totp_generate_and_verify():
from app.services.mfa_service import generate_totp_secret, verify_totp_code
import pyotp


def test_totp_generate_and_verify():
    secret = generate_totp_secret()
    assert isinstance(secret, str) and len(secret) > 0
    code = pyotp.TOTP(secret).now()
    assert verify_totp_code(secret, code)
