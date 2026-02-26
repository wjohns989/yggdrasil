import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
from yggdrasil_mcp.core.config import config
from yggdrasil_mcp.core.context import Domain, get_context
from yggdrasil_mcp.providers.embed import embedding_service
import logging

logger = logging.getLogger(__name__)

class VectorStore:
    """
    Namespaced Vector Storage using ChromaDB.
    Enforces Domain isolation by mapping Domains to Collections.
    """
    def __init__(self, persist_directory: Optional[str] = None):
        self.persist_directory = persist_directory or str(config.vector_db_path)
        self._client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )

    def _get_collection(self, domain: Domain):
        """Retrieve or create a collection for a specific domain."""
        return self._client.get_or_create_collection(
            name=f"ygg_{domain.value}",
            metadata={"hnsw:space": "cosine"} # Default to cosine similarity
        )

    async def upsert_text(self, text: str, identifier: str, metadata: Dict[str, Any] = None):
        """Add or update a text entry."""
        ctx = get_context()
        collection = self._get_collection(ctx.active_domain)
        embedding = await embedding_service.embed_query(text)
        
        kwargs = {
            "ids": [identifier],
            "embeddings": [embedding],
            "documents": [text]
        }
        if metadata:
            kwargs["metadatas"] = [metadata]
            
        collection.upsert(**kwargs)
        logger.debug(f"Upserted vector to {ctx.active_domain.value}: {identifier}")

    async def batch_add_text(self, texts: List[str], ids: List[str], metadatas: List[Dict[str, Any]] = None):
        """Efficiently add multiple entries."""
        ctx = get_context()
        collection = self._get_collection(ctx.active_domain)
        embeddings = await embedding_service.embed_text(texts)
        
        kwargs = {
            "ids": ids,
            "embeddings": embeddings,
            "documents": texts
        }
        if metadatas:
            kwargs["metadatas"] = metadatas
            
        collection.add(**kwargs)
        logger.debug(f"Batch added {len(ids)} vectors to {ctx.active_domain.value}")

    async def add_text(self, text: str, identifier: str, metadata: Dict[str, Any] = None):
        """Add a single text entry to the current active domain."""
        ctx = get_context()
        collection = self._get_collection(ctx.active_domain)
        
        embedding = await embedding_service.embed_query(text)
        
        # ChromaDB requires non-empty metadatas if passed
        kwargs = {
            "ids": [identifier],
            "embeddings": [embedding],
            "documents": [text]
        }
        if metadata:
            kwargs["metadatas"] = [metadata]
            
        collection.add(**kwargs)
        logger.debug(f"Added vector to {ctx.active_domain.value}: {identifier}")

    async def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search the current active domain for similar texts."""
        ctx = get_context()
        collection = self._get_collection(ctx.active_domain)
        
        query_embedding = await embedding_service.embed_query(query)
        
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            include=["documents", "metadatas", "distances"]
        )
        
        output = []
        # results is a dict with lists for ids, distances, etc.
        if results["ids"]:
            for i in range(len(results["ids"][0])):
                output.append({
                    "id": results["ids"][0][i],
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": results["distances"][0][i]
                })
        return output

# Global instance
vector_store = VectorStore()