from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models.user import User
from app.models.mfa import MfaCredential
from app.services.mfa_service import generate_totp_secret, totp_provisioning_uri, verify_totp_code
from pydantic import BaseModel, EmailStr

router = APIRouter(prefix="/mfa", tags=["mfa"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class MfaSetupRequest(BaseModel):
    username: EmailStr


class MfaVerifyRequest(BaseModel):
    username: EmailStr
    code: str


@router.post("/setup")
def mfa_setup(req: MfaSetupRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.username).first()
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    secret = generate_totp_secret()
    cred = MfaCredential(user_id=user.id, type="totp", secret=secret, confirmed=False)
    db.add(cred)
    db.commit()
    db.refresh(cred)
    uri = totp_provisioning_uri(secret, account_name=user.email)
    return {"secret": secret, "otpauth_url": uri}


@router.post("/verify")
def mfa_verify(req: MfaVerifyRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.username).first()
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    cred = db.query(MfaCredential).filter(MfaCredential.user_id == user.id, MfaCredential.type == "totp").order_by(MfaCredential.created_at.desc()).first()
    if not cred:
        raise HTTPException(status_code=404, detail="mfa credential not found")
    ok = verify_totp_code(cred.secret, req.code)
    if not ok:
        raise HTTPException(status_code=400, detail="invalid code")
    cred.confirmed = True
    db.add(cred)
    db.commit()
    return {"status": "verified"}
