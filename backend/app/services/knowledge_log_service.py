"""
Knowledge log pipeline service.
Writes approved logs to XLSX and indexes them in ChromaDB.
"""

from datetime import datetime
from pathlib import Path
import logging
import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.knowledge_log import KnowledgeLog
from app.models.knowledge_base import KnowledgeBaseEntry
from app.services.knowledge_base_service import knowledge_base_service
from app.services.embedding_service import embedding_service
from app.services.chromadb_service import chromadb_service

logger = logging.getLogger(__name__)


class KnowledgeLogService:
    def __init__(self):
        self.kb_path = Path(settings.KNOWLEDGE_BASE_PATH)

    def generate_case_id(self, db: Session) -> str:
        year = datetime.utcnow().year
        count = db.query(KnowledgeLog).filter(
            KnowledgeLog.case_id.like(f"RIG-{year}-%")
        ).count()
        case_no = count + 1
        case_id = f"RIG-{year}-{case_no:05d}"
        while db.query(KnowledgeLog).filter(KnowledgeLog.case_id == case_id).first():
            case_no += 1
            case_id = f"RIG-{year}-{case_no:05d}"
        return case_id

    def append_to_knowledge_file(
        self,
        log_entry: KnowledgeLog,
        reporting_team: str = "",
        resolved_date: datetime | None = None,
    ) -> None:
        self.kb_path.parent.mkdir(parents=True, exist_ok=True)
        normalized_status = (log_entry.status or "").strip().lower()
        auto_resolved = normalized_status in {"resolved", "closed", "fixed"}
        effective_resolved_date = resolved_date or (log_entry.date_logged if auto_resolved else None)

        row = {
            "case_id": log_entry.case_id,
            "problem_type": log_entry.bug_type or "",
            "problem_subtype": log_entry.bug_subtype or "",
            "setup_environment": log_entry.environment or "",
            "observation": log_entry.observation,
            "actual_bug": log_entry.actual_bug,
            "solution": log_entry.solution,
            "status": log_entry.status,
            "reported_by": log_entry.reported_by or "",
            "reporting_team": reporting_team or "",
            "reported_date": log_entry.date_logged.strftime("%d-%m-%Y"),
            "resolved_date": effective_resolved_date.strftime("%d-%m-%Y") if effective_resolved_date else "",
            "year": log_entry.date_logged.year,
            "source": log_entry.source_type,
            "priority_level": log_entry.priority_level or "",
            "rig_id": log_entry.rig_id or "",
            "additional_notes": log_entry.additional_notes or "",
        }

        if self.kb_path.exists():
            try:
                existing = pd.read_excel(self.kb_path)
            except Exception:
                existing = pd.read_csv(self.kb_path)
            updated = pd.concat([existing, pd.DataFrame([row])], ignore_index=True)
        else:
            updated = pd.DataFrame([row])

        # Preserve append-only semantics by always writing full previous + appended rows.
        if self.kb_path.suffix.lower() == ".csv":
            updated.to_csv(self.kb_path, index=False)
        else:
            updated.to_excel(self.kb_path, index=False)

    def upsert_knowledge_base_entry(
        self,
        log_entry: KnowledgeLog,
        db: Session,
        reporting_team: str = "",
        resolved_date: datetime | None = None,
    ) -> None:
        source_map = {
            "admin_manual": "admin_manual",
            "escalation_resolved": "escalation_resolved",
            "admin_helpful": "admin_manual",
            "user_helpful": "user_contribution",
        }
        normalized_status = (log_entry.status or "").strip().lower()
        auto_resolved = normalized_status in {"resolved", "closed", "fixed"}
        effective_resolved_date = resolved_date or (log_entry.date_logged if auto_resolved else None)
        resolved_date_only = effective_resolved_date.date() if effective_resolved_date else None

        existing = db.query(KnowledgeBaseEntry).filter(
            KnowledgeBaseEntry.case_id == log_entry.case_id
        ).first()

        if existing:
            existing.problem_type = log_entry.bug_type or existing.problem_type
            existing.problem_subtype = log_entry.bug_subtype or existing.problem_subtype
            existing.setup_environment = log_entry.environment or existing.setup_environment
            existing.observation = log_entry.observation
            existing.actual_bug = log_entry.actual_bug
            existing.solution = log_entry.solution
            existing.status = log_entry.status
            existing.reported_by = log_entry.reported_by
            existing.reporting_team = reporting_team or existing.reporting_team
            existing.resolved_date = resolved_date_only
            existing.source = source_map.get(log_entry.source_type, "user_contribution")
            existing.source_reference = f"knowledge_log:{log_entry.id}"
            existing.last_modified_at = datetime.utcnow()
            existing.synced_to_excel = log_entry.csv_written
            existing.synced_to_chromadb = log_entry.chroma_indexed
            return

        db.add(
            KnowledgeBaseEntry(
                case_id=log_entry.case_id,
                problem_type=log_entry.bug_type or "unknown",
                problem_subtype=log_entry.bug_subtype or "",
                setup_environment=log_entry.environment or "",
                observation=log_entry.observation,
                actual_bug=log_entry.actual_bug,
                solution=log_entry.solution,
                status=log_entry.status,
                reported_by=log_entry.reported_by,
                reporting_team=reporting_team or "",
                resolved_date=resolved_date_only,
                year=log_entry.date_logged.year,
                source=source_map.get(log_entry.source_type, "user_contribution"),
                source_reference=f"knowledge_log:{log_entry.id}",
                synced_to_excel=log_entry.csv_written,
                synced_to_chromadb=log_entry.chroma_indexed,
            )
        )

    def index_log_in_chromadb(
        self,
        log_entry: KnowledgeLog,
        reporting_team: str = "",
        resolved_date: datetime | None = None,
    ) -> None:
        normalized_status = (log_entry.status or "").strip().lower()
        auto_resolved = normalized_status in {"resolved", "closed", "fixed"}
        effective_resolved_date = resolved_date or (log_entry.date_logged if auto_resolved else None)
        metadata_row = pd.Series(
            {
                "problem_type": log_entry.bug_type or "unknown",
                "problem_subtype": log_entry.bug_subtype or "",
                "setup_environment": log_entry.environment or "",
                "status": log_entry.status,
                "reported_by": log_entry.reported_by or "",
                "reporting_team": reporting_team or "",
                "reported_date": log_entry.date_logged.strftime("%d-%m-%Y"),
                "resolved_date": effective_resolved_date.strftime("%d-%m-%Y") if effective_resolved_date else "",
            }
        )
        doc_row = pd.Series(
            {
                "problem_type": log_entry.bug_type or "unknown",
                "problem_subtype": log_entry.bug_subtype or "",
                "setup_environment": log_entry.environment or "",
                "observation": log_entry.observation,
                "actual_bug": log_entry.actual_bug,
                "solution": log_entry.solution,
            }
        )

        document_text = knowledge_base_service.build_document_text(doc_row)
        metadata = knowledge_base_service.build_metadata(metadata_row, log_entry.case_id)
        metadata["source"] = "user_contribution" if log_entry.source_type == "user_helpful" else log_entry.source_type
        metadata["source_reference"] = f"knowledge_log:{log_entry.id}"
        metadata["priority_level"] = log_entry.priority_level or ""
        metadata["rig_id"] = log_entry.rig_id or ""
        metadata["additional_notes"] = log_entry.additional_notes or ""
        metadata["reporting_team"] = reporting_team or ""
        metadata["resolved_date"] = effective_resolved_date.strftime("%d-%m-%Y") if effective_resolved_date else ""

        embedding = embedding_service.encode(document_text)
        existing = chromadb_service.get_by_ids([log_entry.case_id])
        if existing.get("ids"):
            chromadb_service.update_metadata(ids=[log_entry.case_id], metadatas=[metadata])
        else:
            chromadb_service.add_documents(
                documents=[document_text],
                metadatas=[metadata],
                ids=[log_entry.case_id],
                embeddings=[embedding],
            )

    def process_log_entry(
        self,
        log_entry: KnowledgeLog,
        db: Session,
        reporting_team: str = "",
        resolved_date: datetime | None = None,
    ) -> KnowledgeLog:
        self.append_to_knowledge_file(
            log_entry,
            reporting_team=reporting_team,
            resolved_date=resolved_date,
        )
        log_entry.csv_written = True

        self.index_log_in_chromadb(
            log_entry,
            reporting_team=reporting_team,
            resolved_date=resolved_date,
        )
        log_entry.chroma_indexed = True

        self.upsert_knowledge_base_entry(
            log_entry,
            db,
            reporting_team=reporting_team,
            resolved_date=resolved_date,
        )
        return log_entry


knowledge_log_service = KnowledgeLogService()
