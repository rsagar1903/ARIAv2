"""
Admin endpoints for user management and admin knowledge operations.
"""

from typing import Optional
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.db.session import get_db
from app.core.security import hash_password
from app.core.dependencies import require_admin
from app.models.user import User, UserRole
from app.models.knowledge_log import KnowledgeLog
from app.api.schemas.user import (
    UserCreateRequest,
    UserUpdateRequest,
    PasswordResetRequest,
    UserDetailResponse,
    UserListResponse,
    UserCreatedResponse
)
from app.api.schemas.admin import (
    AdminKnowledgeCreateRequest,
    AdminKnowledgeCreateResponse,
)
from app.api.schemas.auth import MessageResponse
from app.services.knowledge_log_service import knowledge_log_service


router = APIRouter()


@router.get("/users", response_model=UserListResponse)
def list_users(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by username, email, or full name"),
    role: Optional[UserRole] = Query(None, description="Filter by role"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    List all users with pagination and filters
    
    **Admin only**
    """
    # Build query
    query = db.query(User)
    
    # Apply filters
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                User.username.ilike(search_pattern),
                User.email.ilike(search_pattern),
                User.full_name.ilike(search_pattern)
            )
        )
    
    if role:
        query = query.filter(User.role == role)
    
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * page_size
    users = query.order_by(User.created_at.desc()).offset(offset).limit(page_size).all()
    
    return UserListResponse(
        users=[UserDetailResponse.model_validate(user) for user in users],
        total=total,
        page=page,
        page_size=page_size
    )


@router.post("/users", response_model=UserCreatedResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: UserCreateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Create a new user
    
    **Admin only**
    """
    # Check if username already exists
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )
    
    # Check if email already exists
    existing_email = db.query(User).filter(User.email == user_data.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists"
        )
    
    # Create new user
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        full_name=user_data.full_name,
        role=user_data.role,
        team=user_data.team,
        location=user_data.location,
        is_active=True,
        force_password_change=user_data.force_password_change,
        created_by_id=admin.id
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return UserCreatedResponse(
        message="User created successfully",
        user=UserDetailResponse.model_validate(new_user),
        temporary_password=user_data.password  # Return temporary password
    )


@router.get("/users/{user_id}", response_model=UserDetailResponse)
def get_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Get user by ID
    
    **Admin only**
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserDetailResponse.model_validate(user)


@router.put("/users/{user_id}", response_model=UserDetailResponse)
def update_user(
    user_id: UUID,
    user_data: UserUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Update user information
    
    **Admin only**
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Prevent deactivating yourself
    if user.id == admin.id and user_data.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )
    
    # Update fields (only if provided)
    if user_data.email is not None:
        # Check if email is already taken by another user
        existing = db.query(User).filter(
            User.email == user_data.email,
            User.id != user_id
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists"
            )
        user.email = user_data.email
    
    if user_data.full_name is not None:
        user.full_name = user_data.full_name
    
    if user_data.role is not None:
        user.role = user_data.role
    
    if user_data.team is not None:
        user.team = user_data.team
    
    if user_data.location is not None:
        user.location = user_data.location
    
    if user_data.is_active is not None:
        user.is_active = user_data.is_active
    
    db.commit()
    db.refresh(user)
    
    return UserDetailResponse.model_validate(user)


@router.delete("/users/{user_id}", response_model=MessageResponse)
def deactivate_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Deactivate a user (soft delete)
    
    **Admin only**
    
    Note: This doesn't delete the user, just sets is_active to False
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Prevent deactivating yourself
    if user.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )
    
    # Deactivate user
    user.is_active = False
    db.commit()
    
    return MessageResponse(
        message=f"User {user.username} deactivated successfully"
    )


@router.post("/users/{user_id}/reset-password", response_model=MessageResponse)
def reset_user_password(
    user_id: UUID,
    password_data: PasswordResetRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Reset user's password (admin only)
    
    **Admin only**
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update password
    user.password_hash = hash_password(password_data.new_password)
    user.force_password_change = password_data.force_password_change
    db.commit()
    
    return MessageResponse(
        message=f"Password reset successfully for user {user.username}"
    )


@router.get("/stats", response_model=dict)
def get_user_statistics(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Get user statistics
    
    **Admin only**
    """
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()
    admin_users = db.query(User).filter(User.role.in_([UserRole.ADMIN, UserRole.SUPER_ADMIN])).count()
    regular_users = db.query(User).filter(User.role == UserRole.USER).count()
    
    return {
        "total_users": total_users,
        "active_users": active_users,
        "inactive_users": total_users - active_users,
        "admin_users": admin_users,
        "regular_users": regular_users
    }


@router.post(
    "/knowledge/manual-entry",
    response_model=AdminKnowledgeCreateResponse,
    status_code=status.HTTP_201_CREATED
)
def create_admin_knowledge_entry(
    request: AdminKnowledgeCreateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Create a knowledge record manually (admin suo-moto flow).

    **Admin only**
    """
    try:
        case_id = knowledge_log_service.generate_case_id(db)
        log_entry = KnowledgeLog(
            case_id=case_id,
            user_id=admin.id,
            conversation_id=None,
            message_id=None,
            date_logged=datetime.utcnow(),
            observation=request.observation,
            actual_bug=request.actual_bug,
            solution=request.solution,
            bug_type=request.bug_type or "admin_manual",
            bug_subtype=request.bug_subtype,
            rig_id=request.rig_id,
            environment=request.environment,
            reported_by=request.reported_by or admin.username,
            status=request.status or "active",
            priority_level=request.priority_level,
            additional_notes=request.additional_notes,
            is_admin_reviewed=True,
            source_type="admin_manual",
            csv_written=False,
            chroma_indexed=False,
        )
        db.add(log_entry)
        db.flush()

        knowledge_log_service.process_log_entry(
            log_entry,
            db,
            reporting_team=request.reporting_team or admin.team or "",
            resolved_date=datetime.utcnow() if (request.status or "").strip().lower() == "resolved" else None,
        )
        db.commit()
        db.refresh(log_entry)

        return AdminKnowledgeCreateResponse(
            message=f"Knowledge record created as {log_entry.case_id}",
            case_id=log_entry.case_id,
            knowledge_log_id=log_entry.id,
            csv_written=log_entry.csv_written,
            chroma_indexed=log_entry.chroma_indexed,
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating admin knowledge entry: {str(e)}",
        )
