import json
from typing import Optional, List, Dict
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.packs.ullr.engine import ullr_engine
from yggdrasil_mcp.packs.ullr.osint import osint_provider
from yggdrasil_mcp.packs.ullr.visual import visual_intel
from yggdrasil_mcp.packs.ullr.breach import breach_analyzer
from yggdrasil_mcp.packs.ullr.darkweb import dark_search
from yggdrasil_mcp.packs.ullr.intelligence import intel_correlator
from yggdrasil_mcp.packs.ullr.metadata import metadata_analyzer, visual_fingerprinter
from yggdrasil_mcp.core.bus import bus, Event
from uuid import uuid4
import logging
import aiofiles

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
        name="ullr.visual_search", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Perform a sovereign reverse image search using Yandex (via GhostNetwork)."
    )
    async def visual_search(image_url: str) -> str:
        results = await visual_intel.yandex_reverse_search(image_url)
        if not results:
            return "No visually similar results found."
        
        formatted = ["### Sovereign Visual Search Results:"]
        for r in results:
            formatted.append(f"- **{r['title']}**: {r['url']}")
        return "\n".join(formatted)

    @ygg_tool(
        mcp=mcp, 
        name="ullr.analyze_image_metadata", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.FILE,
        description="Extract high-value intelligence metadata (EXIF, GPS, Hardware) from a local image file."
    )
    async def analyze_image_metadata(image_path: str) -> str:
        async with aiofiles.open(image_path, mode='rb') as f:
            data = await f.read()
            metadata = metadata_analyzer.extract_from_bytes(data)
            phash = visual_fingerprinter.generate_phash(data)
            
        return json.dumps({
            "path": image_path,
            "metadata": metadata,
            "phash": phash
        }, indent=2)

    @ygg_tool(
        mcp=mcp, 
        name="ullr.visual_search_sota", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Perform a SOTA reverse image search using Yandex (via GhostBrowser)."
    )
    async def visual_search_sota(image_url: str) -> str:
        results = await yandex_sota.search(image_url)
        if not results:
            return "No visually similar results found via SOTA browser search."
        
        formatted = ["### SOTA Visual Search Results:"]
        for r in results:
            formatted.append(f"- **{r['title']}**: {r['url']}")
        return "\n".join(formatted)

    @ygg_tool(
        mcp=mcp, 
        name="ullr.dark_search", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Search for hidden services on the dark web via Ahmia (strictly via Tor)."
    )
    async def dark_search_tool(query: str) -> str:
        results = await dark_search.ahmia_search(query)
        if not results:
            return "No dark web records found."
        
        formatted = [f"### Ahmia Dark Web Results for '{query}':"]
        for r in results:
            formatted.append(f"- **{r['title']}**\n  URL: {r['url']}\n  Snippet: {r['snippet']}")
        return "\n".join(formatted)

    @ygg_tool(
        mcp=mcp, 
        name="ullr.ghost_recon", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Full-spectrum anonymous investigation across surface, deep, and dark web."
    )
    async def ghost_recon(query: str) -> str:
        report = await intel_correlator.comprehensive_investigation(query)
        return json.dumps(report, indent=2)

    @ygg_tool(
        mcp=mcp, 
        name="ullr.match_face", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.FILE,
        description="Match a face in an image against a local gallery directory."
    )
    async def match_face(image_path: str, gallery_dir: str) -> str:
        matches = visual_intel.local_face_match(image_path, gallery_dir)
        if not matches:
            return "No matches found in local gallery."
        return f"Face matches found: {', '.join(matches)}"

    @ygg_tool(
        mcp=mcp, 
        name="ullr.search_breach", 
        domain=Domain.ULLR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Check if an email or username exists in public data breaches."
    )
    async def search_breach(identifier: str) -> str:
        leaks = await breach_analyzer.check_leak(identifier)
        if not leaks:
            return f"No public breach records found for '{identifier}'."
        return f"Breach records found in: {', '.join(leaks)}"

    @ygg_tool(
        mcp=mcp, 
        name="ullr.handoff_to_loki", 
        domain=Domain.ULLR, 
        action=Action.BRIDGE, 
        resource_type=ResourceType.TOOL,
        description="Pass an OSINT finding (IP, Domain, Email) to Loki for discrete vulnerability check."
    )
    async def handoff_to_loki(target_type: str, value: str) -> str:
        # Publish handoff event
        await bus.publish(Event(
            id=str(uuid4()),
            type="ullr.target_handoff",
            source="ullr",
            payload={"target_type": target_type, "value": value}
        ))
        return f"Successfully handed off {target_type} '{value}' to Loki for discrete checking."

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
        "citation_pack": citation_pack,
        "visual_search": visual_search,
        "visual_search_sota": visual_search_sota,
        "match_face": match_face,
        "search_breach": search_breach,
        "handoff_to_loki": handoff_to_loki,
        "dark_search": dark_search_tool,
        "ghost_recon": ghost_recon,
        "analyze_image_metadata": analyze_image_metadata
    }