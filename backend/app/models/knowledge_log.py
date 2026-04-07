from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

from app.db.session import Base


class KnowledgeLog(Base):
    """Source-of-truth structured log for helpful/admin case capture."""
    __tablename__ = "knowledge_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(String(100), unique=True, nullable=False, index=True)

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    conversation_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    message_id = Column(UUID(as_uuid=True), nullable=True, index=True)

    date_logged = Column(DateTime, default=datetime.utcnow, nullable=False)
    observation = Column(Text, nullable=False)
    actual_bug = Column(Text, nullable=False)
    solution = Column(Text, nullable=False)

    bug_type = Column(String(100), nullable=True, index=True)
    bug_subtype = Column(String(200), nullable=True)
    rig_id = Column(String(100), nullable=True, index=True)
    environment = Column(String(100), nullable=True)
    reported_by = Column(String(200), nullable=True)
    status = Column(String(50), nullable=False, default="active")
    priority_level = Column(String(50), nullable=True)
    additional_notes = Column(Text, nullable=True)

    is_admin_reviewed = Column(Boolean, default=False, nullable=False)
    source_type = Column(String(50), nullable=False, default="user_helpful")

    csv_written = Column(Boolean, default=False, nullable=False, index=True)
    chroma_indexed = Column(Boolean, default=False, nullable=False, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

