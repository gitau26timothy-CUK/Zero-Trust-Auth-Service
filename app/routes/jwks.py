from fastapi import APIRouter
from app.services.jwt_service import jwt_service

router = APIRouter()


@router.get("/jwks.json")
def jwks():
    return jwt_service.jwks()
