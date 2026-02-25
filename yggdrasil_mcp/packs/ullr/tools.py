import json
from typing import Optional, List, Dict
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.packs.ullr.engine import ullr_engine
from yggdrasil_mcp.packs.ullr.osint import osint_provider
import logging

logger = logging.getLogger(__name__)

def register_ullr_tools(mcp: FastMCP):
    
    @ygg_tool(
        mcp=mcp, 
        name="ullr.deep_research", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="High-OpSec deep research. Performs unauthenticated web search and extracts full content from top results."
    )
    async def deep_research(query: str, limit: int = 3) -> str:
        return await ullr_engine.deep_research(query, limit=limit)

    @ygg_tool(
        mcp=mcp, 
        name="ullr.osint_user", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Check for a username's existence across multiple social and professional platforms."
    )
    async def osint_user(username: str) -> str:
        results = await osint_provider.find_user(username)
        if not results:
            return f"No public profiles found for username: '{username}'."
        
        formatted = [f"### OSINT Results for '{username}':"]
        for r in results:
            formatted.append(f"- **{r['platform']}**: {r['url']}")
        return "\n".join(formatted)

    @ygg_tool(
        mcp=mcp, 
        name="ullr.recon_domain", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Gather DNS intelligence and infrastructure mapping for a domain."
    )
    async def recon_domain(domain: str) -> str:
        data = osint_provider.recon_domain(domain)
        return json.dumps(data, indent=2)

    @ygg_tool(
        mcp=mcp, 
        name="ullr.extract_site", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Extract clean Markdown content from a specific URL without boilerplate."
    )
    async def extract_site(url: str) -> str:
        content = await ullr_engine.extract_content(url)
        if not content:
            return "Failed to extract content from the provided URL."
        return content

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
        "deep_research": deep_research,
        "osint_user": osint_user,
        "recon_domain": recon_domain,
        "extract_site": extract_site,
        "citation_pack": citation_pack
    }