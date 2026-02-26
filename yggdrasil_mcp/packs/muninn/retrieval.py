import logging
import json
from typing import List, Dict, Any
from yggdrasil_mcp.storage.vector import vector_store
from yggdrasil_mcp.storage.sql import sql_storage
from yggdrasil_mcp.core.context import get_context

logger = logging.getLogger(__name__)

class HybridRetriever:
    """
    Combines Vector (Semantic) and FTS5 (Keyword) search results.
    Uses Reciprocal Rank Fusion (RRF) to merge rankings.
    """
    
    async def retrieve(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        ctx = get_context()
        domain = ctx.active_domain.value
        
        # 1. Parallel collection
        import asyncio
        tasks = [
            vector_store.search(query, limit=limit * 2),
            asyncio.to_thread(sql_storage.search_keyword, query, domain, limit=limit * 2)
        ]
        
        results = await asyncio.gather(*tasks)
        vector_results = results[0]
        keyword_results = results[1]
        
        # 2. Reciprocal Rank Fusion (RRF)
        # Formula: score = sum( 1 / (rank + k) )
        k = 60
        scores = {} # id -> score
        doc_map = {} # id -> doc
        
        # Rank vector results
        for i, res in enumerate(vector_results):
            doc_id = res["id"]
            scores[doc_id] = scores.get(doc_id, 0) + (1.0 / (i + k))
            doc_map[doc_id] = res
            
        # Rank keyword results
        for i, res in enumerate(keyword_results):
            doc_id = res["id"]
            scores[doc_id] = scores.get(doc_id, 0) + (1.0 / (i + k))
            if doc_id not in doc_map:
                # Map SQL result to consistent format
                doc_map[doc_id] = {
                    "id": doc_id,
                    "text": res["content"],
                    "metadata": json.loads(res["metadata_json"]),
                    "distance": 0.5 # Neutral distance for keyword hits
                }
                
        # 3. Sort and filter
        sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        
        final_results = []
        for doc_id in sorted_ids[:limit]:
            doc = doc_map[doc_id]
            doc["rrf_score"] = scores[doc_id]
            final_results.append(doc)
            
        return final_results

# Global instance
hybrid_retriever = HybridRetriever()
