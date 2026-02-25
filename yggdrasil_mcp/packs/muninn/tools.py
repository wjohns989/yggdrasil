import json
from typing import Optional, Dict, Any, List
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.storage.vector import vector_store
from yggdrasil_mcp.providers.llm import llm_service
import logging

logger = logging.getLogger(__name__)

def register_muninn_tools(mcp: FastMCP):
    
    @ygg_tool(
        mcp=mcp, 
        name="muninn.add_memory", 
        domain=Domain.MUNINN, 
        action=Action.WRITE, 
        resource_type=ResourceType.MEMORY,
        description="Store a new memory snippet into the Muninn coding knowledge base."
    )
    async def add_memory(content: str, memory_id: str, metadata: Optional[str] = None) -> str:
        meta_dict = {}
        if metadata:
            try:
                meta_dict = json.loads(metadata)
            except json.JSONDecodeError:
                logger.warning("Failed to parse metadata JSON in add_memory.")
                meta_dict = {"raw_metadata": metadata}
                
        await vector_store.add_text(text=content, identifier=memory_id, metadata=meta_dict)
        return f"Successfully added memory '{memory_id}' to Muninn."

    @ygg_tool(
        mcp=mcp, 
        name="muninn.search_memory", 
        domain=Domain.MUNINN, 
        action=Action.READ, 
        resource_type=ResourceType.MEMORY,
        description="Search the Muninn coding knowledge base using semantic similarity."
    )
    async def search_memory(query: str, limit: int = 5) -> str:
        results = await vector_store.search(query=query, limit=limit)
        if not results:
            return "No relevant memories found."
        
        formatted = ["### Search Results:"]
        for r in results:
            formatted.append(f"- **ID**: {r['id']} (Distance: {r['distance']:.4f})\\n  **Content**: {r['text']}")
        return "\\n".join(formatted)

    @ygg_tool(
        mcp=mcp, 
        name="muninn.hunt_memory", 
        domain=Domain.MUNINN, 
        action=Action.READ, 
        resource_type=ResourceType.MEMORY,
        description="Proactive agentic retrieval. Expands the query using the local LLM before searching the Muninn knowledge base."
    )
    async def hunt_memory(query: str, limit: int = 5) -> str:
        # 1. Expand query via LLM
        prompt = f"Expand the following search query with synonyms and related technical concepts to improve vector search recall. Query: '{query}'. Return ONLY the expanded keywords separated by spaces, no preamble."
        expanded_query = await llm_service.generate(prompt)
        
        # 2. Search using expanded query
        combined_query = f"{query} {expanded_query}"
        logger.info(f"Hunt Memory Expanded Query: {combined_query}")
        
        results = await vector_store.search(query=combined_query, limit=limit)
        if not results:
            return "No relevant memories found even after query expansion."
            
        formatted = [f"### Hunt Results (Expanded: {expanded_query}):"]
        for r in results:
            formatted.append(f"- **ID**: {r['id']} (Distance: {r['distance']:.4f})\\n  **Content**: {r['text']}")
        return "\\n".join(formatted)

    return {
        "add_memory": add_memory,
        "search_memory": search_memory,
        "hunt_memory": hunt_memory
    }