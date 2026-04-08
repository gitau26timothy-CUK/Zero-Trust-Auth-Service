from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import SessionLocal
from app.models.user import User
from app.models.device import Device
import uuid

router = APIRouter(prefix="/device", tags=["device"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class DeviceRegisterRequest(BaseModel):
    username: str
    name: str = ""
    fingerprint: str = ""
    public_key: str = ""


@router.post("/register")
def register(req: DeviceRegisterRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.username).first()
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    device_id = str(uuid.uuid4())
    dev = Device(device_id=device_id, user_id=user.id, public_key=req.public_key, fingerprint=req.fingerprint, name=req.name)
    db.add(dev)
    db.commit()
    db.refresh(dev)
    return {"device_id": dev.device_id, "name": dev.name}
*** End Patch