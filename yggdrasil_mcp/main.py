from mcp.server.fastmcp import FastMCP
import asyncio

# Initialize FastMCP Server
mcp = FastMCP("Yggdrasil", dependencies=["pydantic", "fastembed", "httpx", "sqlite-utils"])

@mcp.tool()
async def status() -> str:
    """Returns the current status of the Yggdrasil MCP server and its packs."""
    # TODO: Implement pack status checks
    return "Yggdrasil is Online. Packs: [Starting...]"

def run():
    """Entry point for the yggdrasil command."""
    mcp.run()

if __name__ == "__main__":
    run()
