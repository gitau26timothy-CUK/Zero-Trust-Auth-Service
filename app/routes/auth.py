from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from app.schemas import LoginRequest, TokenResponse
from app.deps.rate_limit import login_rate_limit
from app.services.rate_limiter import increment_login_counters
from app.db import SessionLocal
from app.models.user import User
from app.models.session import Session as SessionModel
from app.services.jwt_service import jwt_service
import datetime

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

router = APIRouter(prefix="/auth", tags=["auth"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db), rl=Depends(login_rate_limit)):
    user = db.query(User).filter(User.email == req.username).first()
    if not user:
        # create a dev seed user (password = "password")
        pw_hash = pwd_ctx.hash("password")
        user = User(email=req.username, password_hash=pw_hash)
        db.add(user)
        db.commit()
        db.refresh(user)
    if not pwd_ctx.verify(req.password, user.password_hash):
        # increment failed counters for username and ip
        try:
            increment_login_counters(username=rl.get("username"), ip=rl.get("ip"))
        except Exception:
            pass
        raise HTTPException(status_code=401, detail="invalid credentials")
    access = jwt_service.create_access_token(subject=str(user.id))
    refresh = jwt_service.create_refresh_token(subject=str(user.id))
    # store refresh token jti in sessions
    decoded = jwt_service.decode_token(refresh)
    s = SessionModel(jti=decoded.get("jti"), user_id=user.id, expires_at=datetime.datetime.utcfromtimestamp(decoded.get("exp")))
    # attach device_id if provided
    if getattr(req, "device_id", None):
        s.device_id = req.device_id
    db.add(s)
    db.commit()
    resp = {"access_token": access, "refresh_token": refresh}
    if s.device_id:
        resp["device_id"] = s.device_id
    return resp


@router.post("/refresh", response_model=TokenResponse)
async def refresh(request, db: Session = Depends(get_db)):
    # token is received as json {"refresh_token": "..."}
    body = await request.json()
    rt = body.get("refresh_token")
    if not rt:
        raise HTTPException(status_code=400, detail="missing refresh_token")
    try:
        decoded = jwt_service.decode_token(rt)
    except Exception:
        raise HTTPException(status_code=400, detail="invalid token")
    jti = decoded.get("jti")
    session = db.query(SessionModel).filter(SessionModel.jti == jti).first()
    if not session or session.revoked:
        raise HTTPException(status_code=401, detail="token revoked or not found")
    # device-bound enforcement: if session has a device_id, require device_id match and handle WebAuthn assertion if needed
    body = await request.json()
    req_device_id = body.get("device_id")
    if session.device_id:
        if not req_device_id or req_device_id != session.device_id:
            raise HTTPException(status_code=401, detail="device mismatch or missing device_id")
        # check device record for WebAuthn public key; if present, require assertion fields
        from app.models.device import Device
        dev = db.query(Device).filter(Device.device_id == session.device_id, Device.revoked == False).first()
        if dev and dev.public_key:
            clientDataJSON_b64 = body.get("clientDataJSON")
            authenticatorData_b64 = body.get("authenticatorData")
            signature_b64 = body.get("signature")
            if not (clientDataJSON_b64 and authenticatorData_b64 and signature_b64):
                raise HTTPException(status_code=401, detail="webauthn assertion required for device-bound refresh")
            import base64
            from app.services.webauthn_service import complete_authentication
            try:
                client_data = base64.b64decode(clientDataJSON_b64)
                auth_data = base64.b64decode(authenticatorData_b64)
                signature = base64.b64decode(signature_b64)
                # dev.public_key is base64-encoded string
                pubkey = base64.b64decode(dev.public_key)
                complete_authentication(client_data, auth_data, signature, session.device_id, pubkey, session.user_id)
            except Exception:
                raise HTTPException(status_code=401, detail="webauthn assertion verification failed")
    # rotate: revoke old session and issue new refresh
    session.revoked = True
    db.add(session)
    db.commit()
    new_refresh = jwt_service.create_refresh_token(subject=decoded.get("sub"))
    new_access = jwt_service.create_access_token(subject=decoded.get("sub"))
    new_dec = jwt_service.decode_token(new_refresh)
    new_s = SessionModel(jti=new_dec.get("jti"), user_id=session.user_id, expires_at=datetime.datetime.utcfromtimestamp(new_dec.get("exp")))
    db.add(new_s)
    db.commit()
    return {"access_token": new_access, "refresh_token": new_refresh}


@router.post("/logout")
def logout(body: dict, db: Session = Depends(get_db)):
    # expects {"refresh_token": "..."}
    rt = body.get("refresh_token")
    if not rt:
        raise HTTPException(status_code=400, detail="missing refresh_token")
    try:
        decoded = jwt_service.decode_token(rt)
    except Exception:
        raise HTTPException(status_code=400, detail="invalid token")
    jti = decoded.get("jti")
    session = db.query(SessionModel).filter(SessionModel.jti == jti).first()
    if session:
        session.revoked = True
        db.add(session)
        db.commit()
    return {"status": "ok"}
