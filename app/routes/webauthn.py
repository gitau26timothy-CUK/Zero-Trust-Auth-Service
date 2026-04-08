from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models.user import User
from app.models.webauthn import WebAuthnCredential
from app.services.webauthn_service import begin_registration, complete_registration, begin_authentication, complete_authentication
import base64

router = APIRouter(prefix="/webauthn", tags=["webauthn"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/register/options")
def register_options(body: dict, db: Session = Depends(get_db)):
    username = body.get("username")
    display = body.get("displayName")
    if not username:
        raise HTTPException(status_code=400, detail="username required")
    user = db.query(User).filter(User.email == username).first()
    if not user:
        # create user stub
        user = User(email=username, password_hash="")
        db.add(user)
        db.commit()
        db.refresh(user)
    options = begin_registration(user.id, username, display)
    # fido2 options is serializable; return as is
    return options


@router.post("/register/complete")
def register_complete(body: dict, db: Session = Depends(get_db)):
    username = body.get("username")
    clientDataJSON_b64 = body.get("clientDataJSON")
    attestationObject_b64 = body.get("attestationObject")
    if not (username and clientDataJSON_b64 and attestationObject_b64):
        raise HTTPException(status_code=400, detail="missing fields")
    user = db.query(User).filter(User.email == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    try:
        client_data = base64.b64decode(clientDataJSON_b64)
        att_obj = base64.b64decode(attestationObject_b64)
        res = complete_registration(user.id, client_data, att_obj)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    # store credential
    cred = WebAuthnCredential(user_id=user.id, credential_id=res["credential_id"], public_key=res["public_key"], sign_count=res["sign_count"])
    db.add(cred)
    db.commit()
    # also create a device record linked to this credential
    from base64 import b64encode
    from app.models.device import Device
    pub_b64 = b64encode(res["public_key"]).decode()
    existing = db.query(Device).filter(Device.device_id == res["credential_id"]).first()
    if not existing:
        dev = Device(device_id=res["credential_id"], user_id=user.id, public_key=pub_b64, name=(body.get("displayName") or "webauthn"))
        db.add(dev)
        db.commit()
    return {"status": "ok", "credential_id": res["credential_id"]}


@router.post("/auth/options")
def auth_options(body: dict, db: Session = Depends(get_db)):
    username = body.get("username")
    if not username:
        raise HTTPException(status_code=400, detail="username required")
    user = db.query(User).filter(User.email == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    creds = db.query(WebAuthnCredential).filter(WebAuthnCredential.user_id == user.id).all()
    allow_credentials = []
    for c in creds:
        allow_credentials.append({"id": c.credential_id, "type": "public-key"})
    options = begin_authentication(user.id, allow_credentials=allow_credentials)
    return options


@router.post("/auth/complete")
def auth_complete(body: dict, db: Session = Depends(get_db)):
    username = body.get("username")
    credentialId = body.get("id")
    clientDataJSON_b64 = body.get("clientDataJSON")
    authenticatorData_b64 = body.get("authenticatorData")
    signature_b64 = body.get("signature")
    if not (username and credentialId and clientDataJSON_b64 and authenticatorData_b64 and signature_b64):
        raise HTTPException(status_code=400, detail="missing fields")
    user = db.query(User).filter(User.email == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    cred = db.query(WebAuthnCredential).filter(WebAuthnCredential.user_id == user.id, WebAuthnCredential.credential_id == credentialId).first()
    if not cred:
        raise HTTPException(status_code=404, detail="credential not found")
    try:
        client_data = base64.b64decode(clientDataJSON_b64)
        auth_data = base64.b64decode(authenticatorData_b64)
        signature = base64.b64decode(signature_b64)
        res = complete_authentication(client_data, auth_data, signature, credentialId, cred.public_key, user.id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    # update sign_count
    cred.sign_count = res.auth_data.sign_count if hasattr(res, 'auth_data') else cred.sign_count
    db.add(cred)
    db.commit()
    return {"status": "ok"}
