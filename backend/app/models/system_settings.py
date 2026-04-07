from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.session import Base


class SystemSetting(Base):
    """System configuration key-value store"""
    __tablename__ = "system_settings"
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Key-value
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=False)
    data_type = Column(String(20), nullable=False)  # string, integer, boolean, json
    
    # Metadata
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=True, index=True)  # retrieval, ml, ui, etc.
    
    # Tracking
    updated_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    updated_by = relationship("User")
    
    def __repr__(self):
        return f"<SystemSetting {self.key}={self.value}>"