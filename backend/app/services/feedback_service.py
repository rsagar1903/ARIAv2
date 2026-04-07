"""
Feedback processing service.
Stores feedback events and provides feedback statistics.
"""

import logging
import math
from typing import Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.feedback import FeedbackEvent
from app.models.message import FeedbackType

logger = logging.getLogger(__name__)


class FeedbackService:
    def __init__(self):
        logger.info("FeedbackService initialized")

    def calculate_feedback_weight(
        self,
        user_expertise: str,
        time_since_feedback_days: float
    ) -> float:
        expertise_weight = {
            "user": 1.0,
            "admin": 1.3,
            "super_admin": 1.5,
        }.get(user_expertise, 1.0)
        time_weight = math.exp(-0.01 * time_since_feedback_days)
        total_weight = expertise_weight * time_weight
        return max(0.5, min(total_weight, 2.0))

    def process_feedback(
        self,
        case_id: str,
        feedback_type: FeedbackType,
        db: Session
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Compatibility method for existing endpoints.
        Relevance-learning mutation is disabled by design.
        """
        logger.info(
            f"Recorded feedback for case {case_id} (type={feedback_type.value}). "
            "Relevance updates are disabled."
        )
        return 1.0, {"case_id": case_id, "learning_update_applied": False}

    def get_case_stats(self, case_id: str, db: Session) -> Dict[str, Any]:
        positive_feedback = db.query(func.count(FeedbackEvent.id)).filter(
            FeedbackEvent.case_id == case_id,
            FeedbackEvent.feedback_type == FeedbackType.HELPFUL
        ).scalar() or 0

        negative_feedback = db.query(func.count(FeedbackEvent.id)).filter(
            FeedbackEvent.case_id == case_id,
            FeedbackEvent.feedback_type == FeedbackType.NOT_HELPFUL
        ).scalar() or 0

        resolution_count = db.query(func.count(FeedbackEvent.id)).filter(
            FeedbackEvent.case_id == case_id,
            FeedbackEvent.feedback_type == FeedbackType.RESOLVED
        ).scalar() or 0

        total = positive_feedback + negative_feedback + resolution_count
        return {
            "case_id": case_id,
            "total_retrievals": int(total),
            "positive_feedback": int(positive_feedback),
            "negative_feedback": int(negative_feedback),
            "resolution_count": int(resolution_count),
        }


feedback_service = FeedbackService()
