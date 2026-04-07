from sqlalchemy import Column, String, Boolean, DateTime, Integer, ForeignKey, Text, Date
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.session import Base


class KnowledgeBaseEntry(Base):
    """Knowledge base fault case (synced with Excel file)"""
    __tablename__ = "knowledge_base_entries"
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Unique case identifier
    case_id = Column(String(100), unique=True, nullable=False, index=True)
    
    # Content (matches Excel columns)
    problem_type = Column(String(100), nullable=False, index=True)
    problem_subtype = Column(String(200), nullable=True)
    setup_environment = Column(String(100), nullable=True)
    observation = Column(Text, nullable=False)
    actual_bug = Column(Text, nullable=False)
    solution = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="active")
    
    # Metadata
    reported_by = Column(String(200), nullable=True)
    reporting_team = Column(String(100), nullable=True)
    team_coordinator = Column(String(200), nullable=True)
    reported_date = Column(Date, nullable=True)
    resolved_date = Column(Date, nullable=True)
    year = Column(Integer, nullable=True, index=True)
    
    # Tracking
    added_by_admin_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    added_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_modified_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Source tracking
    source = Column(String(50), nullable=False)  # initial_import, admin_manual, escalation_resolved, user_contribution
    source_reference = Column(String(200), nullable=True)  # e.g., "escalation:uuid" or "conversation:uuid"
    
    # Sync status
    synced_to_chromadb = Column(Boolean, default=False, nullable=False)
    synced_to_excel = Column(Boolean, default=False, nullable=False)
    sync_error = Column(Text, nullable=True)
    
    # Relationships
    added_by = relationship("User", foreign_keys=[added_by_admin_id])
    last_modified_by = relationship("User", foreign_keys=[last_modified_by_id])
    
    def __repr__(self):
        return f"<KnowledgeBaseEntry {self.case_id}>"