"""
Test escalation workflow
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message, MessageRole
from app.models.escalation import Escalation, EscalationStatus, EscalationPriority


def create_test_conversation():
    """Create test conversation and message for escalation testing"""
    
    db: Session = SessionLocal()
    
    try:
        # Get admin user
        admin = db.query(User).filter(User.username == "admin").first()
        
        if not admin:
            print("❌ Admin user not found. Run seed_admin.py first.")
            return
        
        # Create test conversation
        conversation = Conversation(
            user_id=admin.id,
            title="Test Escalation - MIL-STD-1553 Issue"
        )
        
        db.add(conversation)
        db.flush()
        
        # Create test message
        message = Message(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content="MIL-STD-1553 bus showing intermittent errors. System says replace transformer but issue persists.",
            is_query=True
        )
        
        db.add(message)
        db.commit()
        
        print("✅ Test conversation created!")
        print(f"   Conversation ID: {conversation.id}")
        print(f"   Message ID: {message.id}")
        print(f"   User ID: {admin.id}")
        print("\nYou can now test escalation endpoints with these IDs.")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    create_test_conversation()