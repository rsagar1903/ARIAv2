"""
Feedback endpoints for collecting user feedback
"""

from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.message import Message, FeedbackType, MessageRole
from app.models.feedback import FeedbackEvent
from app.models.conversation import Conversation
from app.models.knowledge_log import KnowledgeLog
from app.services.feedback_service import feedback_service
from app.services.knowledge_log_service import knowledge_log_service
from app.api.schemas.feedback import (
    FeedbackSubmitRequest,
    QuickFeedbackRequest,
    CaseLogRequest,
    CaseLogResponse,
    NotHelpfulDetailRequest,
    FeedbackResponse,
    FeedbackStatsResponse
)
from app.api.schemas.auth import MessageResponse


router = APIRouter()


def ensure_feedback_context(
    conversation_id: UUID,
    message_id: UUID,
    current_user: User,
    db: Session
) -> tuple[Conversation, Message]:
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()

    if not conversation:
        conversation = Conversation(
            id=conversation_id,
            user_id=current_user.id,
            title="Case Feedback Log"
        )
        db.add(conversation)
        db.flush()

    message = db.query(Message).filter(
        Message.id == message_id,
        Message.conversation_id == conversation.id
    ).first()
    if not message:
        message = Message(
            id=message_id,
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content="Feedback source message"
        )
        db.add(message)
        db.flush()

    return conversation, message


@router.post("/submit", response_model=FeedbackResponse)
def submit_feedback(
    feedback_data: FeedbackSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submit detailed feedback on a response
    
    **Process:**
    1. Record feedback in database
    2. Keep feedback for analytics/records
    3. No ranking mutation is applied
    """
    # Verify message exists and belongs to user
    message = db.query(Message).filter(Message.id == feedback_data.message_id).first()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    # Verify user owns this message's conversation
    conversation = db.query(Conversation).filter(
        Conversation.id == message.conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to provide feedback on this message"
        )
    
    # Calculate feedback weight based on user expertise
    feedback_weight = feedback_service.calculate_feedback_weight(
        user_expertise=current_user.role.value,
        time_since_feedback_days=0  # New feedback
    )
    
    # Create feedback event
    feedback_event = FeedbackEvent(
        user_id=current_user.id,
        conversation_id=message.conversation_id,
        message_id=message.id,
        case_id=feedback_data.case_id,
        feedback_type=feedback_data.feedback_type,
        rating=feedback_data.rating,
        comment=feedback_data.comment,
        time_to_resolution_hours=feedback_data.time_to_resolution_hours,
        feedback_weight=feedback_weight
    )
    
    db.add(feedback_event)
    
    # Update message with feedback
    message.feedback_given = feedback_data.feedback_type
    
    # Process feedback (record-only mode)
    try:
        _score, _meta = feedback_service.process_feedback(
            case_id=feedback_data.case_id,
            feedback_type=feedback_data.feedback_type,
            db=db
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing feedback: {str(e)}"
        )
    
    # Commit to database
    db.commit()
    db.refresh(feedback_event)
    
    return FeedbackResponse(
        message="Feedback recorded successfully",
        feedback_id=feedback_event.id,
        case_id=feedback_data.case_id
    )


@router.post("/quick", response_model=MessageResponse)
def submit_quick_feedback(
    feedback_data: QuickFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submit quick thumbs up/down feedback (no message tracking)
    
    Useful for:
    - Testing feedback system
    - Quick reactions to search results
    - Lightweight feedback collection
    """
    # Determine feedback type
    feedback_type = FeedbackType.HELPFUL if feedback_data.is_helpful else FeedbackType.NOT_HELPFUL
    
    # Process feedback (record-only mode)
    try:
        _score, _meta = feedback_service.process_feedback(
            case_id=feedback_data.case_id,
            feedback_type=feedback_type,
            db=db
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing feedback: {str(e)}"
        )
    
    db.commit()
    
    feedback_text = "helpful" if feedback_data.is_helpful else "not helpful"
    
    return MessageResponse(
        message=f"Marked case {feedback_data.case_id} as {feedback_text}. Feedback stored."
    )


@router.post("/log-case", response_model=CaseLogResponse)
def log_helpful_case(
    request: CaseLogRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Structured helpful flow:
    1) Record helpful feedback
    2) Write structured knowledge_log row
    3) Append to CSV/XLSX + index in ChromaDB
    """
    conversation, message = ensure_feedback_context(
        conversation_id=request.conversation_id,
        message_id=request.message_id,
        current_user=current_user,
        db=db
    )

    feedback_weight = feedback_service.calculate_feedback_weight(
        user_expertise=current_user.role.value,
        time_since_feedback_days=0
    )

    feedback_event = FeedbackEvent(
        user_id=current_user.id,
        conversation_id=conversation.id,
        message_id=message.id,
        case_id=request.case_id,
        feedback_type=FeedbackType.HELPFUL,
        comment="Structured case log submitted via helpful flow",
        feedback_weight=feedback_weight
    )
    db.add(feedback_event)
    message.feedback_given = FeedbackType.HELPFUL

    try:
        feedback_service.process_feedback(
            case_id=request.case_id,
            feedback_type=FeedbackType.HELPFUL,
            db=db
        )

        case_id = knowledge_log_service.generate_case_id(db)
        date_logged = request.date_logged or datetime.utcnow()
        log_entry = KnowledgeLog(
            case_id=case_id,
            user_id=current_user.id,
            conversation_id=conversation.id,
            message_id=message.id,
            date_logged=date_logged,
            observation=request.observation,
            actual_bug=request.actual_bug,
            solution=request.solution,
            bug_type=request.bug_type,
            bug_subtype=request.bug_subtype,
            rig_id=request.rig_id,
            environment=request.environment,
            reported_by=request.reported_by or current_user.username,
            status=request.status or "active",
            priority_level=request.priority_level,
            additional_notes=(
                request.additional_notes or ""
            ) + f"\n\nReferenced case: {request.case_id}",
            is_admin_reviewed=request.is_admin_reviewed,
            source_type="admin_helpful" if current_user.role.value in ["admin", "super_admin"] else "user_helpful",
            csv_written=False,
            chroma_indexed=False
        )
        db.add(log_entry)
        db.flush()

        knowledge_log_service.process_log_entry(
            log_entry,
            db,
            reporting_team=current_user.team or "",
        )

        db.commit()
        db.refresh(log_entry)

        return CaseLogResponse(
            message="Case logged successfully and sent to relearning pipeline",
            case_id=log_entry.case_id,
            knowledge_log_id=log_entry.id,
            csv_written=log_entry.csv_written,
            chroma_indexed=log_entry.chroma_indexed
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error logging helpful case: {str(e)}"
        )


@router.post("/not-helpful", response_model=MessageResponse)
def submit_not_helpful_details(
    request: NotHelpfulDetailRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Detailed not-helpful flow with optional qualitative fields.
    """
    conversation, message = ensure_feedback_context(
        conversation_id=request.conversation_id,
        message_id=request.message_id,
        current_user=current_user,
        db=db
    )

    feedback_weight = feedback_service.calculate_feedback_weight(
        user_expertise=current_user.role.value,
        time_since_feedback_days=0
    )
    qualitative_comment = (
        f"Why not helpful: {request.why_not_helpful or 'N/A'}\n"
        f"What would help: {request.what_would_help or 'N/A'}"
    )

    feedback_event = FeedbackEvent(
        user_id=current_user.id,
        conversation_id=conversation.id,
        message_id=message.id,
        case_id=request.case_id,
        feedback_type=FeedbackType.NOT_HELPFUL,
        comment=qualitative_comment,
        feedback_weight=feedback_weight
    )
    db.add(feedback_event)
    message.feedback_given = FeedbackType.NOT_HELPFUL

    try:
        feedback_service.process_feedback(
            case_id=request.case_id,
            feedback_type=FeedbackType.NOT_HELPFUL,
            db=db
        )
        db.commit()
        return MessageResponse(
            message="Not-helpful feedback recorded. Escalation is recommended if issue persists."
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error recording not-helpful feedback: {str(e)}"
        )


@router.get("/stats/{case_id}", response_model=FeedbackStatsResponse)
def get_case_feedback_stats(
    case_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get feedback statistics for a specific case
    
    Shows:
    - Total retrievals
    - Positive/negative feedback counts
    - Resolution count
    - Current relevance score
    - Popularity score
    """
    try:
        stats = feedback_service.get_case_stats(case_id, db)
        return FeedbackStatsResponse(**stats)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting stats: {str(e)}"
        )


@router.get("/history", response_model=dict)
def get_user_feedback_history(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's feedback history
    """
    feedback_events = db.query(FeedbackEvent).filter(
        FeedbackEvent.user_id == current_user.id
    ).order_by(
        FeedbackEvent.created_at.desc()
    ).limit(limit).all()
    
    return {
        "total": len(feedback_events),
        "feedback": [
            {
                "id": str(event.id),
                "case_id": event.case_id,
                "feedback_type": event.feedback_type.value,
                "rating": event.rating,
                "created_at": event.created_at.isoformat()
            }
            for event in feedback_events
        ]
    }
