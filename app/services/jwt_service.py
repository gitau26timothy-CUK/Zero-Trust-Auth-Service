import json
import time
import uuid
from typing import Tuple
from jose import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.backends import default_backend

from app.config import ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS, JWT_PRIVATE_KEY_PATH, JWT_PUBLIC_KEY_PATH

ALGORITHM = "RS256"

def _generate_rsa_keypair() -> Tuple[bytes, bytes]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048, backend=default_backend())
    priv_pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    pub_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return priv_pem, pub_pem

class JWTService:
    def __init__(self):
        if JWT_PRIVATE_KEY_PATH and JWT_PUBLIC_KEY_PATH:
            with open(JWT_PRIVATE_KEY_PATH, "rb") as f:
                self._priv = f.read()
            with open(JWT_PUBLIC_KEY_PATH, "rb") as f:
                self._pub = f.read()
        else:
            self._priv, self._pub = _generate_rsa_keypair()
        # expose jwk
        self._kid = str(uuid.uuid4())

    def jwks(self):
        # Return a minimal JWKS with public key in PEM (consumers can convert)
        return {"keys": [{"kid": self._kid, "kty": "RSA", "use": "sig", "alg": ALGORITHM, "pem": self._pub.decode()}]}

    def create_access_token(self, subject: str, scopes: list = None) -> str:
        now = int(time.time())
        exp = now + ACCESS_TOKEN_EXPIRE_MINUTES * 60
        payload = {"sub": subject, "iat": now, "exp": exp, "jti": str(uuid.uuid4()), "scopes": scopes or []}
        token = jwt.encode(payload, self._priv, algorithm=ALGORITHM, headers={"kid": self._kid})
        return token

    def create_refresh_token(self, subject: str) -> str:
        now = int(time.time())
        exp = now + REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600
        payload = {"sub": subject, "iat": now, "exp": exp, "jti": str(uuid.uuid4()), "typ": "refresh"}
        token = jwt.encode(payload, self._priv, algorithm=ALGORITHM, headers={"kid": self._kid})
        return token

    def decode_token(self, token: str) -> dict:
        return jwt.decode(token, self._pub, algorithms=[ALGORITHM])

jwt_service = JWTService()
