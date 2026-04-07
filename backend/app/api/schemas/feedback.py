"""
Pydantic schemas for feedback operations
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID

from app.models.message import FeedbackType


# ============================================
# REQUEST SCHEMAS
# ============================================

class FeedbackSubmitRequest(BaseModel):
    """Submit feedback on a response"""
    message_id: UUID = Field(..., description="ID of the message being rated")
    case_id: str = Field(..., description="ID of the case that was most helpful")
    feedback_type: FeedbackType = Field(..., description="Type of feedback")
    rating: Optional[int] = Field(None, ge=1, le=5, description="Optional 1-5 star rating")
    comment: Optional[str] = Field(None, max_length=1000, description="Optional comment")
    time_to_resolution_hours: Optional[float] = Field(None, ge=0, description="Hours to resolve issue")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message_id": "123e4567-e89b-12d3-a456-426614174000",
                "case_id": "RIG-2024-00001",
                "feedback_type": "resolved",
                "rating": 5,
                "comment": "Solution worked perfectly!",
                "time_to_resolution_hours": 0.5
            }
        }


class QuickFeedbackRequest(BaseModel):
    """Quick thumbs up/down feedback"""
    case_id: str = Field(..., description="ID of the case")
    is_helpful: bool = Field(..., description="True if helpful, False if not helpful")
    
    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "RIG-2024-00001",
                "is_helpful": True
            }
        }


class CaseLogRequest(BaseModel):
    """Structured case log request after helpful feedback."""
    conversation_id: UUID
    message_id: UUID
    case_id: str = Field(..., description="Referenced case id")

    # Locked fields for regular users (admins can edit in UI)
    date_logged: Optional[datetime] = None
    observation: str = Field(..., min_length=3, max_length=2000)
    actual_bug: str = Field(..., min_length=3, max_length=2000)
    solution: str = Field(..., min_length=3, max_length=5000)

    # Editable fields
    bug_type: Optional[str] = Field(None, max_length=100)
    bug_subtype: Optional[str] = Field(None, max_length=200)
    rig_id: Optional[str] = Field(None, max_length=100)
    environment: Optional[str] = Field(None, max_length=100)
    reported_by: Optional[str] = Field(None, max_length=200)
    status: Optional[str] = Field("active", max_length=50)
    priority_level: Optional[str] = Field(None, max_length=50)
    additional_notes: Optional[str] = Field(None, max_length=3000)
    is_admin_reviewed: bool = False


class NotHelpfulDetailRequest(BaseModel):
    """Detailed not-helpful submission with optional qualitative fields."""
    conversation_id: UUID
    message_id: UUID
    case_id: str
    why_not_helpful: Optional[str] = Field(None, max_length=1000)
    what_would_help: Optional[str] = Field(None, max_length=1000)


# ============================================
# RESPONSE SCHEMAS
# ============================================

class FeedbackResponse(BaseModel):
    """Feedback submission response"""
    message: str
    feedback_id: UUID
    case_id: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Feedback recorded successfully",
                "feedback_id": "123e4567-e89b-12d3-a456-426614174000",
                "case_id": "RIG-2024-00001"
            }
        }


class CaseLogResponse(BaseModel):
    """Structured case log response."""
    message: str
    case_id: str
    knowledge_log_id: UUID
    csv_written: bool
    chroma_indexed: bool


class FeedbackStatsResponse(BaseModel):
    """Feedback statistics for a case"""
    case_id: str
    total_retrievals: int
    positive_feedback: int
    negative_feedback: int
    resolution_count: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "RIG-2024-00001",
                "total_retrievals": 25,
                "positive_feedback": 18,
                "negative_feedback": 2,
                "resolution_count": 15
            }
        }
