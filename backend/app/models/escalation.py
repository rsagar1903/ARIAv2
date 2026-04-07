from sqlalchemy import Column, String, DateTime, ForeignKey, Enum, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.db.session import Base


class EscalationStatus(str, enum.Enum):
    """Escalation status"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class EscalationPriority(str, enum.Enum):
    """Escalation priority"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Escalation(Base):
    """Escalated cases requiring admin attention"""
    __tablename__ = "escalations"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # References
    created_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False, index=True)
    message_id = Column(UUID(as_uuid=True), ForeignKey("messages.id"), nullable=False)
    
    # Escalation details
    status = Column(Enum(EscalationStatus), default=EscalationStatus.PENDING, nullable=False, index=True)
    priority = Column(Enum(EscalationPriority), default=EscalationPriority.MEDIUM, nullable=False, index=True)
    
    # Problem description
    problem_description = Column(Text, nullable=False)
    original_query = Column(Text, nullable=False)
    context_snapshot = Column(JSONB, nullable=True)  # Snapshot of conversation
    
    # Assignment
    assigned_to_admin_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    assigned_at = Column(DateTime, nullable=True)
    
    # Resolution
    admin_solution = Column(Text, nullable=True)
    resolved_by_admin_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # Knowledge base creation
    created_case_id = Column(String(100), nullable=True)  # Reference to KB entry if created
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    created_by_user = relationship("User", foreign_keys=[created_by_user_id], back_populates="escalations_created")
    assigned_to_admin = relationship("User", foreign_keys=[assigned_to_admin_id])
    resolved_by_admin = relationship("User", foreign_keys=[resolved_by_admin_id])
    conversation = relationship("Conversation", back_populates="escalation")
    
    def __repr__(self):
        return f"<Escalation {self.id} - {self.status.value}>"