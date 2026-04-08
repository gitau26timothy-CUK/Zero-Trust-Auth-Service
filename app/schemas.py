from pydantic import BaseModel, EmailStr
from typing import Optional

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: Optional[str]
    device_id: Optional[str]

class LoginRequest(BaseModel):
    username: EmailStr
    password: str
    device_id: Optional[str] = None
