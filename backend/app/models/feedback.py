from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, Enum, Text, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.session import Base
from app.models.message import FeedbackType


class FeedbackEvent(Base):
    """User feedback on assistant responses"""
    __tablename__ = "feedback_events"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # References
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False, index=True)
    message_id = Column(UUID(as_uuid=True), ForeignKey("messages.id"), nullable=False, index=True)
    
    # Case that was most relevant
    case_id = Column(String(100), nullable=False, index=True)
    
    # Feedback details
    feedback_type = Column(Enum(FeedbackType), nullable=False, index=True)
    rating = Column(Integer, nullable=True)  # Optional 1-5 star rating
    comment = Column(Text, nullable=True)
    time_to_resolution_hours = Column(Numeric(8, 2), nullable=True)
    
    # Weight applied to relevance score update (calculated)
    feedback_weight = Column(Numeric(4, 2), nullable=False)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="feedback_events")
    message = relationship("Message", back_populates="feedback_events")
    
    def __repr__(self):
        return f"<FeedbackEvent {self.id} - {self.feedback_type.value}>"