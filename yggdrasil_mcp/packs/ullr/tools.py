import json
import httpx
from typing import Optional, Dict, Any, List
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.core.config import config
import logging

logger = logging.getLogger(__name__)

def register_ullr_tools(mcp: FastMCP):
    
    @ygg_tool(
        mcp=mcp, 
        name="ullr.search", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Perform a lawful web search using the Tavily API."
    )
    async def search(query: str, limit: int = 5) -> str:
        # In a production app, the API key would be in config.
        # For now, we'll try to get it from environment or return a mock if not set.
        api_key = config.model_dump().get("tavily_api_key")
        if not api_key:
            return "Tavily API Key not configured. Please set YGG_TAVILY_API_KEY."

        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": api_key,
                        "query": query,
                        "search_depth": "basic",
                        "max_results": limit
                    },
                    timeout=10.0
                )
                resp.raise_for_status()
                data = resp.json()
                
                results = data.get("results", [])
                if not results:
                    return "No search results found."
                
                formatted = [f"### Ullr Search Results for '{query}':"]
                for r in results:
                    formatted.append(f"- **Title**: {r['title']}\n  **URL**: {r['url']}\n  **Snippet**: {r['content'][:200]}...")
                return "\n".join(formatted)
        except Exception as e:
            logger.error(f"Ullr Search failed: {e}")
            return f"Search failed: {str(e)}"

    @ygg_tool(
        mcp=mcp, 
        name="ullr.citation_pack", 
        domain=Domain.ULLR, 
        action=Action.WRITE, 
        resource_type=ResourceType.MEMORY,
        description="Save a collection of research sources as a citation pack in the Ullr domain."
    )
    async def citation_pack(task_name: str, sources: List[Dict[str, str]]) -> str:
        content = f"Research Task: {task_name}\n\nSources:\n"
        for s in sources:
            content += f"- {s.get('title', 'Unknown')}: {s.get('url', 'N/A')}\n"
            
        from yggdrasil_mcp.storage.vector import vector_store
        await vector_store.add_text(
            text=content, 
            identifier=f"citation_{task_name}", 
            metadata={"type": "citation", "task": task_name}
        )
        return f"Citation pack for '{task_name}' saved to Ullr."

    return {
        "search": search,
        "citation_pack": citation_pack
    }