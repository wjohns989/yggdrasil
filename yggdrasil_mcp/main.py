from mcp.server.fastmcp import FastMCP
import asyncio
from yggdrasil_mcp.providers.health import health_provider
from yggdrasil_mcp.packs.muninn.tools import register_muninn_tools
from yggdrasil_mcp.packs.mimir.tools import register_mimir_tools
from yggdrasil_mcp.packs.interop.tools import register_interop_tools
from yggdrasil_mcp.packs.kvasir.tools import register_kvasir_tools
from yggdrasil_mcp.packs.ullr.tools import register_ullr_tools
from yggdrasil_mcp.packs.loki.tools import register_loki_tools

# Initialize FastMCP Server
mcp = FastMCP("Yggdrasil", dependencies=["pydantic", "fastembed", "httpx", "sqlite-utils", "chromadb"])

# Register Capability Packs
register_muninn_tools(mcp)
register_mimir_tools(mcp)
register_interop_tools(mcp)
register_kvasir_tools(mcp)
register_ullr_tools(mcp)
register_loki_tools(mcp)

@mcp.tool()
async def status() -> str:
    """Returns the current status of the Yggdrasil MCP server and its packs."""
    health = await health_provider.get_all_health()
    
    ollama_stat = "✅" if health["ollama"]["status"] == "online" else "❌"
    lms_stat = "✅" if health["lm_studio"]["status"] == "online" else "❌"
    
    return (
        f"Yggdrasil is Online.\n"
        f"Local AI Status:\n"
        f"- Ollama: {ollama_stat}\n"
        f"- LM Studio: {lms_stat}\n"
        f"Active Domains: [muninn, mimir]"
    )

def run():
    """Entry point for the yggdrasil command."""
    mcp.run()

if __name__ == "__main__":
    run()