"""
Escalation endpoints for users and admins
"""

from uuid import UUID
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.dependencies import get_current_user, require_admin
from app.models.user import User
from app.models.escalation import Escalation, EscalationStatus, EscalationPriority
from app.models.conversation import Conversation
from app.models.message import Message, MessageRole
from app.models.knowledge_log import KnowledgeLog
from app.services.knowledge_log_service import knowledge_log_service
from app.api.schemas.escalation import (
    EscalationCreateRequest,
    EscalationUpdateRequest,
    EscalationResolveRequest,
    EscalationDetailResponse,
    EscalationListResponse,
    EscalationCreatedResponse,
    EscalationNotificationListResponse,
    EscalationNotificationResponse
)
from app.api.schemas.auth import MessageResponse


router = APIRouter()


# ============================================
# USER ENDPOINTS
# ============================================

@router.post("/create", response_model=EscalationCreatedResponse)
def create_escalation(
    escalation_data: EscalationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create new escalation (user endpoint)
    
    Use when:
    - System can't find relevant cases
    - Suggested solutions don't work
    - Need expert assistance
    """
    # Check if conversation exists, if not create it
    conversation = db.query(Conversation).filter(
        Conversation.id == escalation_data.conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        # Create conversation if it doesn't exist
        conversation = Conversation(
            id=escalation_data.conversation_id,
            user_id=current_user.id,
            title="Escalated Issue - " + escalation_data.problem_description[:50],
            is_escalated=True,
            escalation_status=EscalationStatus.PENDING
        )
        db.add(conversation)
        db.flush()  # Flush to get the ID set
    
    # Check if we need to validate message exists
    # If message already exists, use it; otherwise we'll just store the ID
    message = db.query(Message).filter(
        Message.id == escalation_data.message_id,
        Message.conversation_id == escalation_data.conversation_id
    ).first()
    
    # If message doesn't exist, create a placeholder
    if not message:
        message = Message(
            id=escalation_data.message_id,
            conversation_id=escalation_data.conversation_id,
            role=MessageRole.ASSISTANT,
            content='Escalated message - source message content'
        )
        db.add(message)
        db.flush()  # Flush to ensure it exists
    
    # Check if already escalated
    existing = db.query(Escalation).filter(
        Escalation.conversation_id == escalation_data.conversation_id,
        Escalation.status.in_([EscalationStatus.PENDING, EscalationStatus.IN_PROGRESS])
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This conversation is already escalated"
        )
    
    # Get conversation context (last few messages)
    context_messages = db.query(Message).filter(
        Message.conversation_id == escalation_data.conversation_id
    ).order_by(Message.created_at.desc()).limit(5).all()
    
    context_snapshot = {
        "messages": [
            {
                "role": msg.role.value,
                "content": msg.content[:500],  # Limit length
                "created_at": msg.created_at.isoformat()
            }
            for msg in reversed(context_messages)
        ]
    }

    # Determine the best available original user query.
    provided_query = (escalation_data.original_query or "").strip()
    original_query = provided_query

    if not original_query and message and message.role == MessageRole.USER:
        original_query = (message.content or "").strip()

    if not original_query:
        latest_user_message = db.query(Message).filter(
            Message.conversation_id == escalation_data.conversation_id,
            Message.role == MessageRole.USER
        ).order_by(Message.created_at.desc()).first()
        if latest_user_message and latest_user_message.content:
            original_query = latest_user_message.content.strip()

    if not original_query:
        original_query = escalation_data.problem_description.strip()
    
    # Create escalation
    escalation = Escalation(
        created_by_user_id=current_user.id,
        conversation_id=escalation_data.conversation_id,
        message_id=escalation_data.message_id,
        status=EscalationStatus.PENDING,
        priority=escalation_data.priority,
        problem_description=escalation_data.problem_description,
        original_query=original_query,
        context_snapshot=context_snapshot
    )
    
    db.add(escalation)
    
    # Update conversation status
    conversation.is_escalated = True
    conversation.escalation_status = EscalationStatus.PENDING
    conversation.escalated_at = escalation.created_at
    
    db.commit()
    db.refresh(escalation)
    
    return EscalationCreatedResponse(
        message="Escalation submitted successfully. An admin will review your case shortly.",
        escalation_id=escalation.id,
        status=escalation.status
    )


@router.get("/my-escalations", response_model=list[EscalationDetailResponse])
def get_my_escalations(
    status: Optional[EscalationStatus] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's escalations
    """
    query = db.query(Escalation).filter(
        Escalation.created_by_user_id == current_user.id
    )
    
    if status:
        query = query.filter(Escalation.status == status)
    
    escalations = query.order_by(Escalation.created_at.desc()).all()
    
    return [
        EscalationDetailResponse(
            id=esc.id,
            status=esc.status,
            priority=esc.priority,
            problem_description=esc.problem_description,
            original_query=esc.original_query,
            created_by_username=esc.created_by_user.username,
            created_by_email=esc.created_by_user.email,
            assigned_to_admin_id=esc.assigned_to_admin_id,
            assigned_to_username=esc.assigned_to_admin.username if esc.assigned_to_admin else None,
            assigned_at=esc.assigned_at,
            admin_solution=esc.admin_solution,
            resolved_by_admin_id=esc.resolved_by_admin_id,
            resolved_by_username=esc.resolved_by_admin.username if esc.resolved_by_admin else None,
            resolved_at=esc.resolved_at,
            created_case_id=esc.created_case_id,
            conversation_id=esc.conversation_id,
            message_id=esc.message_id,
            created_at=esc.created_at,
            updated_at=esc.updated_at
        )
        for esc in escalations
    ]


# ============================================
# ADMIN ENDPOINTS
# ============================================

@router.get("/admin/list", response_model=EscalationListResponse)
def list_escalations_admin(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[EscalationStatus] = None,
    priority: Optional[EscalationPriority] = None,
    assigned_to_me: bool = False,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    List all escalations (admin only)
    
    Filters:
    - status: Filter by escalation status
    - priority: Filter by priority
    - assigned_to_me: Show only escalations assigned to me
    """
    # Build query
    query = db.query(Escalation)
    
    if status:
        query = query.filter(Escalation.status == status)
    
    if priority:
        query = query.filter(Escalation.priority == priority)
    
    if assigned_to_me:
        query = query.filter(Escalation.assigned_to_admin_id == admin.id)
    
    # Get total count
    total = query.count()
    
    # Get stats
    pending_count = db.query(Escalation).filter(Escalation.status == EscalationStatus.PENDING).count()
    in_progress_count = db.query(Escalation).filter(Escalation.status == EscalationStatus.IN_PROGRESS).count()
    resolved_count = db.query(Escalation).filter(Escalation.status == EscalationStatus.RESOLVED).count()
    
    # Apply pagination
    offset = (page - 1) * page_size
    escalations = query.order_by(
        Escalation.priority.desc(),
        Escalation.created_at.desc()
    ).offset(offset).limit(page_size).all()
    
    return EscalationListResponse(
        escalations=[
            EscalationDetailResponse(
                id=esc.id,
                status=esc.status,
                priority=esc.priority,
                problem_description=esc.problem_description,
                original_query=esc.original_query,
                created_by_username=esc.created_by_user.username,
                created_by_email=esc.created_by_user.email,
                assigned_to_admin_id=esc.assigned_to_admin_id,
                assigned_to_username=esc.assigned_to_admin.username if esc.assigned_to_admin else None,
                assigned_at=esc.assigned_at,
                admin_solution=esc.admin_solution,
                resolved_by_admin_id=esc.resolved_by_admin_id,
                resolved_by_username=esc.resolved_by_admin.username if esc.resolved_by_admin else None,
                resolved_at=esc.resolved_at,
                created_case_id=esc.created_case_id,
                conversation_id=esc.conversation_id,
                message_id=esc.message_id,
                created_at=esc.created_at,
                updated_at=esc.updated_at
            )
            for esc in escalations
        ],
        total=total,
        page=page,
        page_size=page_size,
        pending_count=pending_count,
        in_progress_count=in_progress_count,
        resolved_count=resolved_count
    )


@router.get("/admin/item/{escalation_id}", response_model=EscalationDetailResponse)
def get_escalation_admin(
    escalation_id: UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Get escalation details (admin only)
    """
    escalation = db.query(Escalation).filter(Escalation.id == escalation_id).first()
    
    if not escalation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escalation not found"
        )
    
    return EscalationDetailResponse(
        id=escalation.id,
        status=escalation.status,
        priority=escalation.priority,
        problem_description=escalation.problem_description,
        original_query=escalation.original_query,
        created_by_username=escalation.created_by_user.username,
        created_by_email=escalation.created_by_user.email,
        assigned_to_admin_id=escalation.assigned_to_admin_id,
        assigned_to_username=escalation.assigned_to_admin.username if escalation.assigned_to_admin else None,
        assigned_at=escalation.assigned_at,
        admin_solution=escalation.admin_solution,
        resolved_by_admin_id=escalation.resolved_by_admin_id,
        resolved_by_username=escalation.resolved_by_admin.username if escalation.resolved_by_admin else None,
        resolved_at=escalation.resolved_at,
        created_case_id=escalation.created_case_id,
        conversation_id=escalation.conversation_id,
        message_id=escalation.message_id,
        created_at=escalation.created_at,
        updated_at=escalation.updated_at
    )


@router.put("/admin/item/{escalation_id}", response_model=MessageResponse)
def update_escalation_admin(
    escalation_id: UUID,
    update_data: EscalationUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Update escalation (admin only)
    
    Can update:
    - Status
    - Priority
    - Assigned admin
    - Solution notes
    """
    escalation = db.query(Escalation).filter(Escalation.id == escalation_id).first()
    
    if not escalation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escalation not found"
        )
    
    # Update fields
    if update_data.status:
        escalation.status = update_data.status
        
        # Update conversation status
        conversation = db.query(Conversation).filter(
            Conversation.id == escalation.conversation_id
        ).first()
        if conversation:
            conversation.escalation_status = update_data.status
    
    if update_data.priority:
        escalation.priority = update_data.priority
    
    if update_data.assigned_to_admin_id:
        escalation.assigned_to_admin_id = update_data.assigned_to_admin_id
        escalation.assigned_at = escalation.updated_at
    
    if update_data.admin_solution:
        escalation.admin_solution = update_data.admin_solution
    
    db.commit()
    
    return MessageResponse(message="Escalation updated successfully")


@router.post("/admin/item/{escalation_id}/resolve", response_model=MessageResponse)
def resolve_escalation_admin(
    escalation_id: UUID,
    resolve_data: EscalationResolveRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Resolve escalation and optionally create KB entry (admin only)
    
    Process:
    1. Mark escalation as resolved
    2. If create_kb_entry=True, add to knowledge base
    3. Update conversation status
    """
    escalation = db.query(Escalation).filter(Escalation.id == escalation_id).first()
    
    if not escalation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escalation not found"
        )
    
    # Update escalation
    resolved_at = datetime.utcnow()
    escalation.status = EscalationStatus.RESOLVED
    escalation.admin_solution = resolve_data.admin_solution
    escalation.resolved_by_admin_id = admin.id
    escalation.resolved_at = resolved_at
    resolution_metadata = {
        "observation": resolve_data.observation,
        "actual_bug": resolve_data.actual_bug,
        "problem_type": resolve_data.problem_type,
        "problem_subtype": resolve_data.problem_subtype,
        "rig_id": resolve_data.rig_id,
        "setup_environment": resolve_data.setup_environment,
        "reported_by": resolve_data.reported_by,
        "reporting_team": resolve_data.reporting_team,
        "record_status": resolve_data.record_status,
        "priority_level": resolve_data.priority_level,
        "time_to_resolve_hours": resolve_data.time_to_resolve_hours,
        "additional_notes": resolve_data.additional_notes,
        "verified_by_admin": resolve_data.verified_by_admin,
        "resolved_at": resolved_at.isoformat()
    }
    existing_context = escalation.context_snapshot or {}
    escalation.context_snapshot = {
        **existing_context,
        "admin_resolution": resolution_metadata,
        "user_notification": {
            "status": "pending",
            "created_at": resolved_at.isoformat(),
            "title": "Administrator resolved your escalation",
            "message": "An administrator has provided a solution to your escalated query."
        }
    }
    
    # Update conversation
    conversation = db.query(Conversation).filter(
        Conversation.id == escalation.conversation_id
    ).first()
    if conversation:
        conversation.escalation_status = EscalationStatus.RESOLVED
        conversation.resolved_at = resolved_at

    # Append admin response as a special assistant message in conversation history
    admin_response_message = Message(
        conversation_id=escalation.conversation_id,
        role=MessageRole.ASSISTANT,
        content=f"[ADMIN RESPONSE]\n\n{resolve_data.admin_solution}",
        strategy_used="ADMIN_RESPONSE",
        message_metadata={
            "source": "escalation_resolution",
            "escalation_id": str(escalation.id),
            "resolved_by_admin_id": str(admin.id),
            "resolved_at": resolved_at.isoformat(),
            "is_admin_response": True
        }
    )
    db.add(admin_response_message)
    
    # Create KB entry if requested
    if resolve_data.create_kb_entry:
        try:
            case_id = knowledge_log_service.generate_case_id(db)
            merged_notes = resolve_data.additional_notes or ""
            if merged_notes:
                merged_notes = f"{merged_notes}\n\nEscalation ID: {escalation.id}"
            else:
                merged_notes = f"Escalation ID: {escalation.id}"

            log_entry = KnowledgeLog(
                case_id=case_id,
                user_id=admin.id,
                conversation_id=escalation.conversation_id,
                message_id=escalation.message_id,
                date_logged=resolved_at,
                observation=(resolve_data.observation or escalation.original_query or escalation.problem_description),
                actual_bug=(resolve_data.actual_bug or escalation.problem_description),
                solution=resolve_data.admin_solution,
                bug_type=resolve_data.problem_type or "escalation",
                bug_subtype=resolve_data.problem_subtype,
                rig_id=resolve_data.rig_id,
                environment=resolve_data.setup_environment,
                reported_by=resolve_data.reported_by or escalation.created_by_user.username,
                status=resolve_data.record_status or "resolved",
                priority_level=resolve_data.priority_level,
                additional_notes=merged_notes,
                is_admin_reviewed=resolve_data.verified_by_admin,
                source_type="escalation_resolved",
                csv_written=False,
                chroma_indexed=False,
            )
            db.add(log_entry)
            db.flush()

            knowledge_log_service.process_log_entry(
                log_entry,
                db,
                reporting_team=resolve_data.reporting_team or escalation.created_by_user.team or "",
                resolved_date=resolved_at,
            )
            escalation.created_case_id = log_entry.case_id

            db.commit()
            
            return MessageResponse(
                message=f"Escalation resolved and added to knowledge base as {log_entry.case_id}"
            )
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error creating KB entry: {str(e)}"
            )
    else:
        db.commit()
        return MessageResponse(message="Escalation resolved successfully")


@router.get("/notifications", response_model=EscalationNotificationListResponse)
def get_user_escalation_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get pending escalation notifications for current user.
    """
    escalations = db.query(Escalation).filter(
        Escalation.created_by_user_id == current_user.id,
        Escalation.status == EscalationStatus.RESOLVED
    ).order_by(Escalation.resolved_at.desc()).all()

    notifications: list[EscalationNotificationResponse] = []

    for esc in escalations:
        context = esc.context_snapshot or {}
        notification = context.get("user_notification") or {}
        if notification.get("status") != "pending":
            continue

        notifications.append(
            EscalationNotificationResponse(
                escalation_id=esc.id,
                conversation_id=esc.conversation_id,
                message_id=esc.message_id,
                title=notification.get("title") or "Administrator resolved your escalation",
                message=notification.get("message") or "An administrator has provided a solution to your escalated query.",
                admin_solution=esc.admin_solution,
                resolved_at=esc.resolved_at,
                created_at=esc.created_at
            )
        )

    return EscalationNotificationListResponse(
        total=len(notifications),
        notifications=notifications
    )


@router.post("/notifications/{escalation_id}/ack", response_model=MessageResponse)
def acknowledge_user_escalation_notification(
    escalation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mark a user escalation notification as acknowledged.
    """
    escalation = db.query(Escalation).filter(
        Escalation.id == escalation_id,
        Escalation.created_by_user_id == current_user.id
    ).first()

    if not escalation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escalation not found"
        )

    context = escalation.context_snapshot or {}
    notification = context.get("user_notification") or {}
    notification["status"] = "acknowledged"
    notification["acknowledged_at"] = datetime.utcnow().isoformat()
    context["user_notification"] = notification
    escalation.context_snapshot = context

    db.commit()

    return MessageResponse(message="Notification acknowledged")


@router.get("/admin/stats", response_model=dict)
def get_escalation_stats(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Get escalation statistics (admin only)
    """
    total = db.query(Escalation).count()
    pending = db.query(Escalation).filter(Escalation.status == EscalationStatus.PENDING).count()
    in_progress = db.query(Escalation).filter(Escalation.status == EscalationStatus.IN_PROGRESS).count()
    resolved = db.query(Escalation).filter(Escalation.status == EscalationStatus.RESOLVED).count()
    
    critical = db.query(Escalation).filter(Escalation.priority == EscalationPriority.CRITICAL).count()
    high = db.query(Escalation).filter(Escalation.priority == EscalationPriority.HIGH).count()
    medium = db.query(Escalation).filter(Escalation.priority == EscalationPriority.MEDIUM).count()
    return {
        "total_escalations": total,
        "pending": pending,
        "in_progress": in_progress,
        "resolved": resolved,
        "critical_priority": critical,
        "high_priority": high
    }
