"""
Pydantic schemas for authentication
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
from uuid import UUID

from app.models.user import UserRole


# Request Schemas
class LoginRequest(BaseModel):
    """Login request body"""
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=3, max_length=100)
    
    class Config:
        json_schema_extra = {
            "example": {
                "username": "admin",
                "password": "admin123"
            }
        }


class ChangePasswordRequest(BaseModel):
    """Change password request"""
    old_password: str = Field(..., min_length=3)
    new_password: str = Field(..., min_length=8)
    
    class Config:
        json_schema_extra = {
            "example": {
                "old_password": "admin123",
                "new_password": "newsecurepassword123"
            }
        }


# ✅ Define UserResponse BEFORE TokenResponse
class UserResponse(BaseModel):
    """User response (without sensitive data)"""
    id: UUID
    username: str
    email: str
    full_name: str
    role: UserRole
    team: Optional[str] = None
    location: Optional[str] = None
    is_active: bool
    force_password_change: bool
    created_at: datetime
    last_login_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True  # Allows SQLAlchemy model conversion


# ✅ Now TokenResponse can use UserResponse directly (no forward reference)
class TokenResponse(BaseModel):
    """Token response"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse  # ✅ Direct reference, not string
    
    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIs...",
                "token_type": "bearer",
                "expires_in": 3600,
                "user": {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "username": "admin",
                    "email": "admin@rig-system.local",
                    "full_name": "System Administrator",
                    "role": "super_admin"
                }
            }
        }


class MessageResponse(BaseModel):
    """Generic message response"""
    message: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Operation successful"
            }
        }