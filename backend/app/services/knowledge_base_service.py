"""
Knowledge base ingestion service
Loads fault cases from Excel/CSV and ingests into ChromaDB
"""

import pandas as pd
from typing import Dict, Any, Optional
from datetime import datetime
import logging
from pathlib import Path
import re

from app.services.chromadb_service import chromadb_service
from app.services.embedding_service import embedding_service
from app.core.config import settings

logger = logging.getLogger(__name__)


class KnowledgeBaseService:
    """Service for managing knowledge base ingestion"""
    
    def __init__(self):
        self.kb_path = settings.KNOWLEDGE_BASE_PATH

    @staticmethod
    def _clean_text(value: Any) -> str:
        """Convert arbitrary cell values to clean text."""
        if value is None:
            return ""
        if isinstance(value, float) and pd.isna(value):
            return ""
        text = str(value).strip()
        if not text or text.lower() in {"nan", "none", "null", "nat"}:
            return ""
        return text

    def _derive_year(self, row: pd.Series) -> int:
        """Best-effort year derivation from row data."""
        current_year = datetime.now().year

        year_value = row.get("year")
        if pd.notna(year_value):
            try:
                year_int = int(float(year_value))
                if 1900 <= year_int <= 3000:
                    return year_int
            except Exception:
                pass

        reported_date = row.get("reported_date")
        if pd.notna(reported_date):
            try:
                if hasattr(reported_date, "year"):
                    return int(reported_date.year)
                text = self._clean_text(reported_date)
                if text:
                    # Match common DD-MM-YYYY / YYYY-MM-DD / slash variants.
                    year_match = re.search(r"(19|20)\d{2}", text)
                    if year_match:
                        return int(year_match.group(0))
            except Exception:
                pass

        return current_year

    def _normalize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize incoming KB data so sparse/dirty sheets don't break ingestion.
        """
        if df is None or df.empty:
            return pd.DataFrame()

        normalized = df.copy()
        normalized.columns = [str(c).strip() for c in normalized.columns]

        required_columns = [
            "case_id",
            "problem_type",
            "problem_subtype",
            "setup_environment",
            "observation",
            "actual_bug",
            "solution",
            "status",
            "reported_by",
            "reporting_team",
            "reported_date",
            "resolved_date",
            "year",
            "source",
            "priority_level",
            "rig_id",
            "additional_notes",
        ]
        for col in required_columns:
            if col not in normalized.columns:
                normalized[col] = None

        # Remove fully empty rows to avoid blank documents.
        normalized = normalized.dropna(how="all")
        return normalized
    
    def build_document_text(self, row: pd.Series) -> str:
        """
        Build searchable text from a knowledge base row
        
        Args:
            row: Pandas series representing one case
        
        Returns:
            Formatted text for embedding
        """
        # Format all relevant fields into searchable text
        parts = []
        
        problem_type = self._clean_text(row.get("problem_type"))
        if problem_type:
            parts.append(f"Problem Type: {problem_type}")
        
        problem_subtype = self._clean_text(row.get("problem_subtype"))
        if problem_subtype:
            parts.append(f"Subtype: {problem_subtype}")
        
        setup_environment = self._clean_text(row.get("setup_environment"))
        if setup_environment:
            parts.append(f"Environment: {setup_environment}")
        
        observation = self._clean_text(row.get("observation"))
        if observation:
            parts.append(f"Observation: {observation}")
        
        actual_bug = self._clean_text(row.get("actual_bug"))
        if actual_bug:
            parts.append(f"Actual Issue: {actual_bug}")
        
        solution = self._clean_text(row.get("solution"))
        if solution:
            parts.append(f"Resolution: {solution}")

        if not parts:
            parts.append("Generic troubleshooting case record")
        
        return "\n".join(parts)
    
    def build_metadata(self, row: pd.Series, case_id: str) -> Dict[str, Any]:
        """
        Build metadata dict for ChromaDB
        """
        # Calculate year from reported_date or use current year
        year = self._derive_year(row)
        
        metadata = {
            # Core identifiers
            "case_id": case_id,
            "problem_type": self._clean_text(row.get("problem_type")) or "unknown",
            "problem_subtype": self._clean_text(row.get("problem_subtype")),
            "setup_environment": self._clean_text(row.get("setup_environment")),
            "status": self._clean_text(row.get("status")) or "active",
            "year": year,

            # Operational usage counters (kept for analytics)
            "total_retrievals": 0,
            "positive_feedback": 0,
            "negative_feedback": 0,
            "resolution_count": 0,

            # Source tracking
            "source": self._clean_text(row.get("source")) or "initial_import",
            "added_date": datetime.now().isoformat(),
        }
        
        return metadata
    
    def load_from_excel(self, file_path: Optional[str] = None) -> pd.DataFrame:
        """
        Load knowledge base from Excel file
        
        Args:
            file_path: Path to Excel file (uses default if None)
        
        Returns:
            DataFrame with fault cases
        """
        if file_path is None:
            file_path = self.kb_path
        
        logger.info(f"Loading knowledge base from: {file_path}")
        
        try:
            # Check if file exists
            if not Path(file_path).exists():
                logger.warning(f"Knowledge base file not found: {file_path}")
                logger.info("Creating empty DataFrame for manual ingestion")
                return pd.DataFrame()
            
            # Try Excel first, then CSV
            try:
                df = pd.read_excel(file_path)
            except:
                df = pd.read_csv(file_path)
            
            normalized_df = self._normalize_dataframe(df)
            logger.info(f"Loaded {len(df)} raw rows, {len(normalized_df)} normalized rows from knowledge base")
            return normalized_df
        
        except Exception as e:
            logger.error(f"Error loading knowledge base: {e}")
            raise
    
    def ingest_to_chromadb(
        self,
        df: pd.DataFrame,
        batch_size: int = 50,
        reset: bool = False
    ) -> int:
        """
        Ingest knowledge base into ChromaDB
        
        Args:
            df: DataFrame with fault cases
            batch_size: Number of documents to process at once
            reset: If True, delete existing collection first
        
        Returns:
            Number of documents ingested
        """
        if df.empty:
            logger.warning("DataFrame is empty, nothing to ingest")
            return 0
        
        # Reset collection if requested
        if reset:
            logger.warning("Resetting ChromaDB collection")
            chromadb_service.reset_collection()
        
        logger.info(f"Starting ingestion of {len(df)} cases")
        
        # Prepare data
        documents = []
        metadatas = []
        ids = []

        used_ids = set()
        skipped_empty = 0
        skipped_duplicate = 0

        for idx, row in df.iterrows():
            # Generate case_id if not present
            case_id = self._clean_text(row.get("case_id"))
            if not case_id:
                case_id = f"RIG-{self._derive_year(row)}-{str(idx).zfill(5)}"

            if case_id in used_ids:
                skipped_duplicate += 1
                logger.warning(
                    f"Skipping duplicate case_id during ingestion: {case_id} (row index {idx})"
                )
                continue
            
            # Build document text
            doc_text = self.build_document_text(row)
            if not self._clean_text(doc_text):
                skipped_empty += 1
                logger.warning(f"Skipping empty content row at index {idx}")
                continue
            
            # Build metadata
            metadata = self.build_metadata(row, case_id)
            
            documents.append(doc_text)
            metadatas.append(metadata)
            ids.append(case_id)
            used_ids.add(case_id)

        if not documents:
            logger.warning("No valid documents produced after normalization; nothing to ingest")
            return 0

        if skipped_empty or skipped_duplicate:
            logger.warning(
                f"Ingestion normalization summary: skipped_empty={skipped_empty}, skipped_duplicate={skipped_duplicate}"
            )
        
        # Generate embeddings
        logger.info("Generating embeddings...")
        embeddings = embedding_service.encode_documents(
            documents,
            show_progress=True
        )
        
        # Add to ChromaDB in batches
        logger.info("Adding to ChromaDB...")
        total_added = 0
        
        for i in range(0, len(documents), batch_size):
            batch_docs = documents[i:i + batch_size]
            batch_meta = metadatas[i:i + batch_size]
            batch_ids = ids[i:i + batch_size]
            batch_emb = embeddings[i:i + batch_size]
            
            chromadb_service.add_documents(
                documents=batch_docs,
                metadatas=batch_meta,
                ids=batch_ids,
                embeddings=batch_emb
            )
            
            total_added += len(batch_docs)
            logger.info(f"Progress: {total_added}/{len(documents)} documents added")
        
        logger.info(f"✅ Ingestion complete! Added {total_added} documents to ChromaDB")
        
        return total_added
    
    def ingest_from_file(
        self,
        file_path: Optional[str] = None,
        reset: bool = False
    ) -> int:
        """
        Load from file and ingest to ChromaDB (convenience method)
        
        Args:
            file_path: Path to Excel/CSV file
            reset: Reset collection before ingesting
        
        Returns:
            Number of documents ingested
        """
        df = self.load_from_excel(file_path)
        return self.ingest_to_chromadb(df, reset=reset)


# Global instance
knowledge_base_service = KnowledgeBaseService()
