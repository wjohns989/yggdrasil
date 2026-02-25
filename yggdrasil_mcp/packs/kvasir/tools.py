import json
import time
from typing import Optional, Dict, Any, List
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.storage.vector import vector_store
from yggdrasil_mcp.providers.llm import llm_service
import logging

logger = logging.getLogger(__name__)

def register_kvasir_tools(mcp: FastMCP):
    
    @ygg_tool(
        mcp=mcp, 
        name="kvasir.add_lore", 
        domain=Domain.KVASIR, 
        action=Action.WRITE, 
        resource_type=ResourceType.MEMORY,
        description="Store a new lore snippet into the Kvasir narrative knowledge base."
    )
    async def add_lore(content: str, lore_id: str, tags: Optional[List[str]] = None) -> str:
        metadata = {"type": "lore", "tags": tags or []}
        await vector_store.add_text(text=content, identifier=lore_id, metadata=metadata)
        return f"Successfully added lore '{lore_id}' to Kvasir."

    @ygg_tool(
        mcp=mcp, 
        name="kvasir.search_lore", 
        domain=Domain.KVASIR, 
        action=Action.READ, 
        resource_type=ResourceType.MEMORY,
        description="Search the Kvasir narrative knowledge base using semantic similarity."
    )
    async def search_lore(query: str, limit: int = 5) -> str:
        results = await vector_store.search(query=query, limit=limit)
        if not results:
            return "No relevant lore found."
        
        formatted = ["### Kvasir Lore Search Results:"]
        for r in results:
            formatted.append(f"- **ID**: {r['id']} (Distance: {r['distance']:.4f})\\n  **Content**: {r['text']}")
        return "\\n".join(formatted)

    @ygg_tool(
        mcp=mcp, 
        name="kvasir.character_sheet", 
        domain=Domain.KVASIR, 
        action=Action.WRITE, 
        resource_type=ResourceType.MEMORY,
        description="Store or update a character sheet in Kvasir."
    )
    async def character_sheet(name: str, bio: str, traits: List[str]) -> str:
        content = f"Character Bio for {name}:\\n{bio}\\nTraits: {', '.join(traits)}"
        metadata = {"type": "character", "name": name}
        await vector_store.add_text(text=content, identifier=f"char_{name}", metadata=metadata)
        return f"Successfully saved character sheet for '{name}'."

    @ygg_tool(
        mcp=mcp, 
        name="kvasir.timeline", 
        domain=Domain.KVASIR, 
        action=Action.WRITE, 
        resource_type=ResourceType.MEMORY,
        description="Add an event to the narrative timeline."
    )
    async def timeline(event_description: str, date_label: str) -> str:
        content = f"Date: {date_label}\\nEvent: {event_description}"
        metadata = {"type": "timeline", "date": date_label}
        await vector_store.add_text(text=content, identifier=f"event_{int(time.time())}", metadata=metadata)
        return f"Successfully added event '{date_label}' to the timeline."

    return {
        "add_lore": add_lore,
        "search_lore": search_lore,
        "character_sheet": character_sheet,
        "timeline": timeline
    }