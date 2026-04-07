"""
Escalation service for creating KB entries from resolved escalations
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
import pandas as pd

from app.models.escalation import Escalation, EscalationStatus
from app.models.knowledge_base import KnowledgeBaseEntry
from app.services.knowledge_base_service import knowledge_base_service
from app.services.chromadb_service import chromadb_service
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)


class EscalationService:
    """Service for managing escalations and creating KB entries"""
    
    def __init__(self):
        logger.info("EscalationService initialized")
    
    def generate_case_id(self, db: Session) -> str:
        """
        Generate unique case ID for new KB entry
        
        Format: RIG-YYYY-NNNNN
        
        Args:
            db: Database session
        
        Returns:
            New case ID
        """
        year = datetime.now().year
        
        # Count existing cases for this year
        count = db.query(KnowledgeBaseEntry).filter(
            KnowledgeBaseEntry.year == year
        ).count()
        
        # Generate ID
        case_number = count + 1
        case_id = f"RIG-{year}-{case_number:05d}"
        
        # Ensure uniqueness
        while db.query(KnowledgeBaseEntry).filter(
            KnowledgeBaseEntry.case_id == case_id
        ).first():
            case_number += 1
            case_id = f"RIG-{year}-{case_number:05d}"
        
        return case_id
    
    def create_kb_entry_from_escalation(
        self,
        escalation: Escalation,
        admin_solution: str,
        observation: Optional[str],
        actual_bug: Optional[str],
        problem_type: str,
        problem_subtype: Optional[str],
        rig_id: Optional[str],
        setup_environment: Optional[str],
        reported_by: Optional[str],
        record_status: Optional[str],
        priority_level: Optional[str],
        time_to_resolve_hours: Optional[float],
        additional_notes: Optional[str],
        verified_by_admin: bool,
        admin_user_id: str,
        db: Session
    ) -> str:
        """
        Create knowledge base entry from resolved escalation
        
        Args:
            escalation: Escalation object
            admin_solution: Admin's solution text
            problem_type: Problem type category
            problem_subtype: Problem subtype
            setup_environment: Setup environment
            admin_user_id: Admin who resolved it
            db: Database session
        
        Returns:
            Created case ID
        """
        try:
            # Generate case ID
            case_id = self.generate_case_id(db)
            
            # Build structured values with safe fallbacks
            resolved_observation = observation or (
                f"{escalation.original_query}\n\nAdditional Details: {escalation.problem_description}"
            )
            resolved_actual_bug = actual_bug or "Issue escalated from user query - see solution for details"
            resolved_problem_type = problem_type or "escalation"
            resolved_setup = setup_environment or rig_id or ""
            resolved_reported_by = reported_by or escalation.created_by_user.username
            resolved_status = record_status or "active"

            solution_notes = []
            if priority_level:
                solution_notes.append(f"Priority: {priority_level}")
            if time_to_resolve_hours is not None:
                solution_notes.append(f"Time to resolve (hours): {time_to_resolve_hours}")
            if additional_notes:
                solution_notes.append(f"Additional notes: {additional_notes}")
            if verified_by_admin:
                solution_notes.append("Verified by admin: yes")
            if solution_notes:
                composed_solution = f"{admin_solution}\n\n" + "\n".join(solution_notes)
            else:
                composed_solution = admin_solution
            
            # Create KB entry in database
            kb_entry = KnowledgeBaseEntry(
                case_id=case_id,
                problem_type=resolved_problem_type,
                problem_subtype=problem_subtype or "",
                setup_environment=resolved_setup,
                observation=resolved_observation[:2000],  # Limit length
                actual_bug=resolved_actual_bug[:2000],
                solution=composed_solution,
                status=resolved_status,
                year=datetime.now().year,
                reported_by=resolved_reported_by,
                reporting_team=escalation.created_by_user.team or "Unknown",
                reported_date=escalation.created_at.date(),
                resolved_date=datetime.now().date(),
                added_by_admin_id=admin_user_id,
                source="escalation_resolved",
                source_reference=f"escalation:{escalation.id}",
                synced_to_chromadb=False,
                synced_to_excel=False
            )
            
            db.add(kb_entry)
            db.flush()  # Get the ID without committing
            
            # Add to ChromaDB
            # Build document text
            doc_text = knowledge_base_service.build_document_text(
                pd.Series({
                    'problem_type': resolved_problem_type,
                    'problem_subtype': problem_subtype,
                    'setup_environment': resolved_setup,
                    'observation': resolved_observation,
                    'actual_bug': resolved_actual_bug,
                    'solution': composed_solution
                })
            )
            
            # Generate embedding
            embedding = embedding_service.encode(doc_text)
            
            # Build metadata
            metadata = knowledge_base_service.build_metadata(
                pd.Series({
                    'problem_type': resolved_problem_type,
                    'problem_subtype': problem_subtype,
                    'setup_environment': resolved_setup,
                    'status': resolved_status,
                    'reported_by': resolved_reported_by,
                    'reporting_team': kb_entry.reporting_team,
                    'reported_date': kb_entry.reported_date.strftime('%d-%m-%Y') if kb_entry.reported_date else None
                }),
                case_id
            )
            
            # Add source tracking
            metadata['source'] = 'escalation_resolved'
            metadata['source_reference'] = f"escalation:{escalation.id}"
            metadata['priority_level'] = priority_level or ""
            metadata['time_to_resolve_hours'] = time_to_resolve_hours or 0
            metadata['verified_by_admin'] = verified_by_admin
            metadata['additional_notes'] = additional_notes or ""
            metadata['rig_id'] = rig_id or ""
            
            # Add to ChromaDB
            chromadb_service.add_documents(
                documents=[doc_text],
                metadatas=[metadata],
                ids=[case_id],
                embeddings=[embedding]
            )
            
            # Mark as synced
            kb_entry.synced_to_chromadb = True
            
            # Update escalation with created case ID
            escalation.created_case_id = case_id
            
            logger.info(f"Created KB entry {case_id} from escalation {escalation.id}")
            
            return case_id
        
        except Exception as e:
            logger.error(f"Error creating KB entry from escalation: {e}")
            raise


# Global instance
escalation_service = EscalationService()
