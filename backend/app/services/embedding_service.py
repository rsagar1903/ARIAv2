"""
Embedding service using Sentence Transformers
"""

from sentence_transformers import SentenceTransformer
from typing import List, Union
import logging
import numpy as np
import warnings

from app.core.config import settings

logger = logging.getLogger(__name__)

# Suppress a known huggingface_hub deprecation warning emitted by downstream libraries.
warnings.filterwarnings(
    "ignore",
    message="`resume_download` is deprecated",
    category=FutureWarning,
    module="huggingface_hub.file_download",
)


class EmbeddingService:
    """Service for generating text embeddings"""
    
    def __init__(self):
        """Initialize embedding model"""
        logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        
        # Load sentence transformer model
        # This will download the model on first run (~80MB)
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
        
        logger.info(f"Embedding model loaded. Dimension: {self.model.get_sentence_embedding_dimension()}")
    
    def encode(
        self,
        texts: Union[str, List[str]],
        batch_size: int = 32,
        show_progress_bar: bool = False
    ) -> Union[List[float], List[List[float]]]:
        """
        Generate embeddings for text(s)
        
        Args:
            texts: Single text string or list of texts
            batch_size: Batch size for encoding
            show_progress_bar: Show progress bar for large batches
        
        Returns:
            Embedding vector(s) as list(s) of floats
        
        Example:
            # Single text
            embedding = service.encode("Bus 3 signal flickering")
            
            # Multiple texts
            embeddings = service.encode(["Query 1", "Query 2"])
        """
        try:
            # Convert to list if single string
            is_single = isinstance(texts, str)
            if is_single:
                texts = [texts]
            
            # Generate embeddings
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=show_progress_bar,
                convert_to_numpy=True
            )
            
            # Convert to list format
            embeddings_list = embeddings.tolist()
            
            # Return single embedding or list
            return embeddings_list[0] if is_single else embeddings_list
        
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise
    
    def encode_query(self, query: str) -> List[float]:
        """
        Generate embedding for a search query
        
        Args:
            query: Search query text
        
        Returns:
            Query embedding vector
        """
        return self.encode(query)
    
    def encode_documents(
        self,
        documents: List[str],
        show_progress: bool = True
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple documents
        
        Args:
            documents: List of document texts
            show_progress: Show progress bar
        
        Returns:
            List of embedding vectors
        """
        return self.encode(
            documents,
            batch_size=32,
            show_progress_bar=show_progress
        )
    
    def similarity(
        self,
        embedding1: List[float],
        embedding2: List[float]
    ) -> float:
        """
        Calculate cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
        
        Returns:
            Similarity score (0-1, higher is more similar)
        """
        # Convert to numpy arrays
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        # Cosine similarity
        similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
        
        return float(similarity)


# Global instance
embedding_service = EmbeddingService()