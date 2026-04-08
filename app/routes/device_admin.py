from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import SessionLocal
from app.models.user import User
from app.models.device import Device

router = APIRouter(prefix="/device/admin", tags=["device-admin"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class DeviceQuery(BaseModel):
    username: str


class DeviceRevokeRequest(BaseModel):
    device_id: str


@router.post("/list")
def list_devices(req: DeviceQuery, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.username).first()
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    devices = db.query(Device).filter(Device.user_id == user.id).all()
    out = []
    for d in devices:
        out.append({"device_id": d.device_id, "name": d.name, "revoked": d.revoked})
    return {"devices": out}


@router.post("/revoke")
def revoke_device(req: DeviceRevokeRequest, db: Session = Depends(get_db)):
    dev = db.query(Device).filter(Device.device_id == req.device_id).first()
    if not dev:
        raise HTTPException(status_code=404, detail="device not found")
    dev.revoked = True
    db.add(dev)
    db.commit()
    return {"status": "revoked", "device_id": dev.device_id}
