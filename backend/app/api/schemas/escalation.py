"""
Pydantic schemas for escalation management
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID

from app.models.escalation import EscalationStatus, EscalationPriority


# ============================================
# REQUEST SCHEMAS
# ============================================

class EscalationCreateRequest(BaseModel):
    """Create escalation request (from user)"""
    conversation_id: UUID = Field(..., description="ID of conversation being escalated")
    message_id: UUID = Field(..., description="ID of message where escalation was triggered")
    problem_description: str = Field(..., min_length=10, max_length=2000, description="Detailed problem description")
    priority: EscalationPriority = Field(EscalationPriority.MEDIUM, description="User-suggested priority")
    original_query: Optional[str] = Field(None, max_length=5000, description="Original user query text")
    
    class Config:
        json_schema_extra = {
            "example": {
                "conversation_id": "123e4567-e89b-12d3-a456-426614174000",
                "message_id": "456e4567-e89b-12d3-a456-426614174000",
                "problem_description": "MIL-STD-1553 bus showing intermittent errors. Tried replacing transformers and checking termination as suggested, but issue persists. System critical - need expert guidance.",
                "priority": "high",
                "original_query": "MIL-STD-1553 bus error appears after 20 minutes of operation"
            }
        }


class EscalationUpdateRequest(BaseModel):
    """Update escalation (admin only)"""
    status: Optional[EscalationStatus] = None
    priority: Optional[EscalationPriority] = None
    assigned_to_admin_id: Optional[UUID] = None
    admin_solution: Optional[str] = Field(None, max_length=5000)
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "in_progress",
                "priority": "high",
                "admin_solution": "Issue was caused by incorrect bus controller configuration..."
            }
        }


class EscalationResolveRequest(BaseModel):
    """Resolve escalation and optionally create KB entry"""
    admin_solution: str = Field(..., min_length=20, max_length=5000, description="Detailed solution")
    create_kb_entry: bool = Field(True, description="Create knowledge base entry from this escalation")
    
    # KB entry fields (if create_kb_entry is True)
    observation: Optional[str] = Field(None, max_length=2000)
    actual_bug: Optional[str] = Field(None, max_length=2000)
    problem_type: Optional[str] = Field(None, max_length=100)
    problem_subtype: Optional[str] = Field(None, max_length=200)
    rig_id: Optional[str] = Field(None, max_length=100, description="RIG identifier")
    setup_environment: Optional[str] = Field(None, max_length=100)
    reported_by: Optional[str] = Field(None, max_length=200)
    reporting_team: Optional[str] = Field(None, max_length=100)
    record_status: Optional[str] = Field("resolved", max_length=50)
    priority_level: Optional[str] = Field(None, max_length=50)
    time_to_resolve_hours: Optional[float] = Field(None, ge=0)
    additional_notes: Optional[str] = Field(None, max_length=3000)
    verified_by_admin: bool = Field(True)
    
    class Config:
        json_schema_extra = {
            "example": {
                "admin_solution": "Root cause was bus controller timing configuration. Updated configuration file with correct timing parameters. Tested for 24 hours - no errors.",
                "create_kb_entry": True,
                "observation": "Intermittent bus parity faults observed after warm-up.",
                "actual_bug": "Controller timing drift due to outdated firmware profile.",
                "problem_type": "h/w bug",
                "rig_id": "RIG-3",
                "reported_by": "Field Technician A",
                "record_status": "resolved",
                "priority_level": "high",
                "time_to_resolve_hours": 2.5,
                "additional_notes": "Validated on burn-in cycle for 24 hours.",
                "verified_by_admin": True,
                "problem_subtype": "MIL-STD-1553",
                "setup_environment": "RIG 3"
            }
        }


# ============================================
# RESPONSE SCHEMAS
# ============================================

class EscalationDetailResponse(BaseModel):
    """Detailed escalation information"""
    id: UUID
    status: EscalationStatus
    priority: EscalationPriority
    
    # Problem
    problem_description: str
    original_query: str
    
    # User info
    created_by_username: str
    created_by_email: str
    
    # Assignment
    assigned_to_admin_id: Optional[UUID] = None
    assigned_to_username: Optional[str] = None
    assigned_at: Optional[datetime] = None
    
    # Resolution
    admin_solution: Optional[str] = None
    resolved_by_admin_id: Optional[UUID] = None
    resolved_by_username: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_case_id: Optional[str] = None
    
    # References
    conversation_id: UUID
    message_id: UUID
    
    # Timestamps
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class EscalationListResponse(BaseModel):
    """List of escalations with pagination"""
    escalations: list[EscalationDetailResponse]
    total: int
    page: int
    page_size: int
    
    # Stats
    pending_count: int
    in_progress_count: int
    resolved_count: int


class EscalationCreatedResponse(BaseModel):
    """Response after creating escalation"""
    message: str
    escalation_id: UUID
    status: EscalationStatus
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Escalation submitted successfully. An admin will review your case shortly.",
                "escalation_id": "123e4567-e89b-12d3-a456-426614174000",
                "status": "pending"
            }
        }


class EscalationNotificationResponse(BaseModel):
    """User-facing escalation notification item"""
    escalation_id: UUID
    conversation_id: UUID
    message_id: Optional[UUID] = None
    title: str
    message: str
    admin_solution: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime


class EscalationNotificationListResponse(BaseModel):
    """List of pending escalation notifications for a user"""
    total: int
    notifications: list[EscalationNotificationResponse]
