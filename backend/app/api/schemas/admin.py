"""
Pydantic schemas for admin knowledge operations.
"""

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AdminKnowledgeCreateRequest(BaseModel):
    """Admin suo-moto knowledge record creation request."""
    observation: str = Field(..., min_length=3, max_length=2000)
    actual_bug: str = Field(..., min_length=3, max_length=2000)
    solution: str = Field(..., min_length=3, max_length=5000)

    bug_type: Optional[str] = Field("admin_manual", max_length=100)
    bug_subtype: Optional[str] = Field(None, max_length=200)
    rig_id: Optional[str] = Field(None, max_length=100)
    environment: Optional[str] = Field(None, max_length=100)
    reported_by: Optional[str] = Field(None, max_length=200)
    reporting_team: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = Field("active", max_length=50)
    priority_level: Optional[str] = Field(None, max_length=50)
    additional_notes: Optional[str] = Field(None, max_length=3000)


class AdminKnowledgeCreateResponse(BaseModel):
    """Response returned after successful manual knowledge entry."""
    message: str
    case_id: str
    knowledge_log_id: UUID
    csv_written: bool
    chroma_indexed: bool
