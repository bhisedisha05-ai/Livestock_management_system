from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    name: str
    email: EmailStr
    phone_number: str
    role_name: str
    farm_name: Optional[str] = None
    created_at: Optional[datetime]

class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    phone_number: str = Field(..., min_length=10, max_length=15)
    role_name: Optional[str] = Field(default=None, min_length=1, max_length=50)
    farm_name: str | None = Field(default=None, max_length=150)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)

    
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ResetTokenResponse(BaseModel):
    reset_token: str
    expires_in_minutes: int = 30


class MessageResponse(BaseModel):
    message: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)    


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role_id: int
    role_name: str