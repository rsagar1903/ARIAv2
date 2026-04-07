"""
ChromaDB service for vector storage and retrieval
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional, Any
import logging
from datetime import datetime
import math

from app.core.config import settings

logger = logging.getLogger(__name__)


class ChromaDBService:
    """Service for managing ChromaDB operations"""
    
    def __init__(self):
        """Initialize ChromaDB client"""
        self.client = chromadb.PersistentClient(
            path=settings.CHROMADB_PATH,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Collection name for RIG fault logs
        self.collection_name = "rig_fault_logs"
        self.collection = None
        
        logger.info(f"ChromaDB initialized at {settings.CHROMADB_PATH}")
    
    def get_or_create_collection(self) -> chromadb.Collection:
        """
        Get existing collection or create new one
        
        Returns:
            ChromaDB collection object
        """
        if self.collection is None:
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={
                    "description": "RIG troubleshooting fault logs with embeddings",
                    "created_at": datetime.utcnow().isoformat()
                }
            )
            logger.info(f"Collection '{self.collection_name}' ready")
        
        return self.collection

    def _sanitize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        cleaned: Dict[str, Any] = {}
        for k, v in (metadata or {}).items():
            if v is None:
                continue
            if isinstance(v, float) and math.isnan(v):
                continue
            if isinstance(v, (str, int, float, bool)):
                cleaned[k] = v
            else:
                cleaned[k] = str(v)
        return cleaned
    
    def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str],
        embeddings: Optional[List[List[float]]] = None
    ) -> None:
        """
        Add documents to ChromaDB
        
        Args:
            documents: List of text documents to store
            metadatas: List of metadata dicts for each document
            ids: List of unique IDs (case_id)
            embeddings: Optional pre-computed embeddings
        """
        collection = self.get_or_create_collection()
        
        cleaned_metadatas = [self._sanitize_metadata(m) for m in metadatas]

        try:
            if embeddings:
                collection.add(
                    documents=documents,
                    metadatas=cleaned_metadatas,
                    ids=ids,
                    embeddings=embeddings
                )
            else:
                collection.add(
                    documents=documents,
                    metadatas=cleaned_metadatas,
                    ids=ids
                )
            
            logger.info(f"Added {len(documents)} documents to ChromaDB")
        
        except Exception as e:
            logger.error(f"Error adding documents to ChromaDB: {e}")
            raise
    
    def search(
        self,
        query_embeddings: List[List[float]],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        where_document: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Search for similar documents
        
        Args:
            query_embeddings: Query embedding vector
            n_results: Number of results to return
            where: Metadata filter (e.g., {"status": "active"})
            where_document: Document content filter
        
        Returns:
            Dictionary with ids, documents, metadatas, distances
        """
        collection = self.get_or_create_collection()
        
        try:
            results = collection.query(
                query_embeddings=query_embeddings,
                n_results=n_results,
                where=where,
                where_document=where_document,
                include=["documents", "metadatas", "distances"]
            )
            
            return results
        
        except Exception as e:
            logger.error(f"Error searching ChromaDB: {e}")
            raise
    
    def update_metadata(
        self,
        ids: List[str],
        metadatas: List[Dict[str, Any]]
    ) -> None:
        """
        Update metadata for existing documents
        
        Args:
            ids: List of document IDs to update
            metadatas: List of new metadata dicts
        """
        collection = self.get_or_create_collection()
        
        cleaned_metadatas = [self._sanitize_metadata(m) for m in metadatas]

        try:
            collection.update(
                ids=ids,
                metadatas=cleaned_metadatas
            )
            logger.info(f"Updated metadata for {len(ids)} documents")
        
        except Exception as e:
            logger.error(f"Error updating metadata: {e}")
            raise
    
    def get_by_ids(self, ids: List[str]) -> Dict[str, Any]:
        """
        Get documents by their IDs
        
        Args:
            ids: List of document IDs
        
        Returns:
            Dictionary with documents and metadatas
        """
        collection = self.get_or_create_collection()
        
        try:
            results = collection.get(
                ids=ids,
                include=["documents", "metadatas"]
            )
            return results
        
        except Exception as e:
            logger.error(f"Error getting documents by IDs: {e}")
            raise
    
    def count(self) -> int:
        """
        Get total number of documents in collection
        
        Returns:
            Document count
        """
        collection = self.get_or_create_collection()
        return collection.count()
    
    def reset_collection(self) -> None:
        """
        Delete and recreate collection (WARNING: deletes all data!)
        """
        try:
            self.client.delete_collection(name=self.collection_name)
            logger.warning(f"Deleted collection '{self.collection_name}'")
            self.collection = None
            self.get_or_create_collection()
            logger.info(f"Recreated collection '{self.collection_name}'")
        
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")
            raise


# Global instance
chromadb_service = ChromaDBService()