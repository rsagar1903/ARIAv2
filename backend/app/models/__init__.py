from app.db.session import Base

# Import all models so they're registered with SQLAlchemy
from .user import User, UserRole
from .conversation import Conversation, EscalationStatus
from .message import Message, MessageRole, FeedbackType
from .feedback import FeedbackEvent
from .knowledge_base import KnowledgeBaseEntry
from .knowledge_log import KnowledgeLog
from .escalation import Escalation, EscalationPriority
from .audit_log import AuditLog
from .system_settings import SystemSetting

__all__ = [
    "Base",
    "User",
    "UserRole",
    "Conversation",
    "Message",
    "MessageRole",
    "FeedbackType",
    "FeedbackEvent",
    "KnowledgeBaseEntry",
    "KnowledgeLog",
    "Escalation",
    "EscalationStatus",
    "EscalationPriority",
    "AuditLog",
    "SystemSetting",
]
