from typing import List, Optional
import numpy as np
from fastembed import TextEmbedding
from yggdrasil_mcp.core.config import config
import logging

logger = logging.getLogger(__name__)

class EmbeddingService:
    """
    Singleton service for generating text embeddings locally.
    Uses fastembed for high-performance CPU inference.
    """
    _instance: Optional[TextEmbedding] = None

    @classmethod
    def get_model(cls) -> TextEmbedding:
        if cls._instance is None:
            logger.info("Initializing fastembed model (BAAI/bge-small-en-v1.5)...")
            # This will download the model on first run to the cache directory
            cls._instance = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
        return cls._instance

    async def embed_text(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of strings.
        Note: fastembed's .embed() returns a generator of numpy arrays.
        """
        model = self.get_model()
        # model.embed is synchronous but fast; we wrap in list to consume generator
        embeddings = list(model.embed(texts))
        return [emb.tolist() for embed_group in embeddings for emb in (embed_group if isinstance(embed_group, (list, np.ndarray)) else [embed_group])]
        
    async def embed_query(self, text: str) -> List[float]:
        """Generate embedding for a single query string."""
        results = await self.embed_text([text])
        return results[0]

# Global instance
embedding_service = EmbeddingService()
