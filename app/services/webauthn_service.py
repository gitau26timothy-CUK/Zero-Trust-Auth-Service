import base64
import pickle
from typing import Dict, Any, Optional
from fido2.server import Fido2Server
from fido2.webauthn import PublicKeyCredentialRpEntity, PublicKeyCredentialUserEntity
from fido2.utils import websafe_encode
from app.config import RP_NAME, RP_ID, ORIGIN
from app.services.redis_client import store_state, pop_state

# FIDO2 server
rp = PublicKeyCredentialRpEntity(RP_ID, RP_NAME)
_server = Fido2Server(rp)

def _user_id_to_bytes(user_id: int) -> bytes:
    return int(user_id).to_bytes(8, "big")

def _reg_key(user_id: int) -> str:
    return f"webauthn:reg:{user_id}"

def _auth_key(user_id: int) -> str:
    return f"webauthn:auth:{user_id}"

def begin_registration(user_id: int, username: str, display_name: str = None, ttl: int = 600) -> Dict[str, Any]:
    user_entity = PublicKeyCredentialUserEntity(_user_id_to_bytes(user_id), username, display_name or username)
    options, state = _server.register_begin(user_entity, user_verification="preferred")
    # persist state in redis (or fallback to in-memory via redis_client)
    store_state(_reg_key(user_id), state, ttl=ttl)
    return options


def complete_registration(user_id: int, client_data_json: bytes, attestation_object: bytes) -> Dict[str, Any]:
    state = pop_state(_reg_key(user_id))
    if not state:
        raise ValueError("registration state not found or expired")
    auth_data = _server.register_complete(state, client_data_json, attestation_object)
    cred = auth_data.credential_data
    return {
        "credential_id": websafe_encode(cred.credential_id).decode(),
        "public_key": cred.public_key,
        "sign_count": auth_data.sign_count,
    }


def begin_authentication(user_id: int, allow_credentials: Optional[list] = None, ttl: int = 600) -> Dict[str, Any]:
    stored = []
    if allow_credentials:
        for c in allow_credentials:
            # each c: {"id": base64url str, "type": "public-key"}
            # fido2 expects raw bytes for credential ids in allow list
            try:
                raw = base64.urlsafe_b64decode(c["id"] + "==")
                stored.append({"id": raw, "type": "public-key"})
            except Exception:
                continue
    options, state = _server.authenticate_begin(stored)
    store_state(_auth_key(user_id), state, ttl=ttl)
    return options


def complete_authentication(client_data_json: bytes, authenticator_data: bytes, signature: bytes, credential_id_b64: str, stored_public_key: bytes, user_id: int):
    state = pop_state(_auth_key(user_id))
    if not state:
        raise ValueError("auth state not found or expired")
    auth_result = _server.authenticate_complete(state, [
        {
            "credential_id": base64.urlsafe_b64decode(credential_id_b64 + "=="),
            "public_key": stored_public_key,
            "sign_count": 0,
        }
    ], client_data_json, authenticator_data, signature)
    return auth_result
*** End Patch