"""
Pydantic schemas for user management
"""

from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime
from uuid import UUID

from app.models.user import UserRole


# ============================================
# REQUEST SCHEMAS
# ============================================

class UserCreateRequest(BaseModel):
    """Schema for creating a new user (admin only)"""
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    full_name: str = Field(..., min_length=1, max_length=200)
    role: UserRole = UserRole.USER
    team: Optional[str] = Field(None, max_length=100)
    location: Optional[str] = Field(None, max_length=100)
    force_password_change: bool = True  # Default: user must change password on first login
    
    @validator('username')
    def username_alphanumeric(cls, v):
        """Ensure username contains only alphanumeric characters and underscores"""
        if not v.replace('_', '').isalnum():
            raise ValueError('Username must contain only letters, numbers, and underscores')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "username": "technician_001",
                "email": "tech001@company.local",
                "password": "TempPass123!",
                "full_name": "John Doe",
                "role": "user",
                "team": "Hardware Team",
                "location": "RIG Lab 2",
                "force_password_change": True
            }
        }


class UserUpdateRequest(BaseModel):
    """Schema for updating a user (admin only)"""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    role: Optional[UserRole] = None
    team: Optional[str] = Field(None, max_length=100)
    location: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "full_name": "John Doe Sr.",
                "team": "Advanced Hardware Team",
                "location": "RIG Lab 3",
                "is_active": True
            }
        }


class PasswordResetRequest(BaseModel):
    """Schema for admin resetting user password"""
    new_password: str = Field(..., min_length=8, max_length=100)
    force_password_change: bool = True
    
    class Config:
        json_schema_extra = {
            "example": {
                "new_password": "NewTempPass456!",
                "force_password_change": True
            }
        }


# ============================================
# RESPONSE SCHEMAS
# ============================================

class UserDetailResponse(BaseModel):
    """Detailed user information (admin view)"""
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
    created_by_id: Optional[UUID] = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "username": "technician_001",
                "email": "tech001@company.local",
                "full_name": "John Doe",
                "role": "user",
                "team": "Hardware Team",
                "location": "RIG Lab 2",
                "is_active": True,
                "force_password_change": False,
                "created_at": "2026-03-10T00:00:00",
                "last_login_at": "2026-03-10T10:00:00",
                "created_by_id": "456e4567-e89b-12d3-a456-426614174001"
            }
        }


class UserListResponse(BaseModel):
    """List of users with pagination info"""
    users: list[UserDetailResponse]
    total: int
    page: int
    page_size: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "users": [
                    {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "username": "admin",
                        "email": "admin@rig-system.local",
                        "full_name": "System Administrator",
                        "role": "super_admin",
                        "is_active": True
                    }
                ],
                "total": 1,
                "page": 1,
                "page_size": 50
            }
        }


class UserCreatedResponse(BaseModel):
    """Response after creating a user"""
    message: str
    user: UserDetailResponse
    temporary_password: Optional[str] = None  # Only returned on creation
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "User created successfully",
                "user": {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "username": "technician_001",
                    "email": "tech001@company.local",
                    "full_name": "John Doe",
                    "role": "user"
                },
                "temporary_password": "TempPass123!"
            }
        }