from sqlalchemy import Column, String, Boolean, DateTime, Integer, ForeignKey, Enum, Text, ARRAY, Numeric
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.db.session import Base


class MessageRole(str, enum.Enum):
    """Message role enumeration"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class FeedbackType(str, enum.Enum):
    """Feedback type enumeration"""
    HELPFUL = "helpful"
    NOT_HELPFUL = "not_helpful"
    RESOLVED = "resolved"


class Message(Base):
    """Individual chat message model"""
    __tablename__ = "messages"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Conversation
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False, index=True)
    
    # Message content
    role = Column(Enum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)
    
    # Query-specific fields (for user messages)
    is_query = Column(Boolean, default=False, nullable=False, index=True)
    query_embedding_id = Column(String(100), nullable=True)  # Reference to ChromaDB
    
    # Response-specific fields (for assistant messages)
    retrieved_case_ids = Column(ARRAY(String), nullable=True)  # Cases used in response
    strategy_used = Column(String(50), nullable=True)  # SYNTHESIZE, SINGLE_BEST, etc.
    confidence_score = Column(Numeric(4, 3), nullable=True)  # 0.000 to 1.000
    response_time_seconds = Column(Numeric(6, 3), nullable=True)
    
    # Feedback
    feedback_given = Column(Enum(FeedbackType), nullable=True)
    
    # Metadata (flexible JSON field)
    message_metadata = Column("metadata", JSONB, nullable=True)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    feedback_events = relationship("FeedbackEvent", back_populates="message", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Message {self.id} - {self.role.value}>"