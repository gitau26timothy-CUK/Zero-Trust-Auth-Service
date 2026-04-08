import pyotp
import base64
from urllib.parse import quote

def generate_totp_secret() -> str:
    # Return a base32 secret
    return pyotp.random_base32()

def totp_provisioning_uri(secret: str, account_name: str, issuer: str = "ZeroTrustAuth") -> str:
    # Return an otpauth:// URL suitable for QR code generation
    return pyotp.totp.TOTP(secret).provisioning_uri(name=account_name, issuer=issuer)

def verify_totp_code(secret: str, code: str) -> bool:
    try:
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=1)
    except Exception:
        return False
