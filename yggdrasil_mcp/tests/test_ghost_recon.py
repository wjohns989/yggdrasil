import pytest
import json
from unittest.mock import patch, MagicMock, AsyncMock
from yggdrasil_mcp.core.context import YggContext, Domain, set_context
from yggdrasil_mcp.packs.ullr.tools import register_ullr_tools
from mcp.server.fastmcp import FastMCP

@pytest.fixture
def mock_mcp():
    return FastMCP("Test")

@pytest.mark.asyncio
async def test_ghost_recon_full_loop(mock_mcp):
    # Mock all engines
    with patch("yggdrasil_mcp.packs.ullr.engine.ullr_engine.search", new_callable=AsyncMock) as mock_surface, \
         patch("yggdrasil_mcp.packs.ullr.osint.osint_provider.find_user", new_callable=AsyncMock) as mock_social, \
         patch("yggdrasil_mcp.packs.ullr.darkweb.dark_search.ahmia_search", new_callable=AsyncMock) as mock_dark:
        
        mock_surface.return_value = [{"title": "Surface Result", "href": "http://site.com"}]
        mock_social.return_value = [{"platform": "Reddit", "url": "http://reddit.com/u/target"}]
        mock_dark.return_value = [{"title": "Onion Hidden Service", "url": "http://target.onion"}]
        
        tools = register_ullr_tools(mock_mcp)
        recon_tool = tools["ghost_recon"]
        
        set_context(YggContext(active_domain=Domain.ULLR))
        
        result_json = await recon_tool(query="target_user")
        result = json.loads(result_json)
        
        assert result["surface_web_count"] > 0
        assert len(result["social_hits"]) > 0
        assert result["dark_web_hits"] > 0
        assert "intelligence_summary" in result
        assert len(result["intelligence_summary"]) > 10

@pytest.mark.asyncio
async def test_dark_search_tool(mock_mcp):
    with patch("yggdrasil_mcp.packs.ullr.darkweb.dark_search.ahmia_search", new_callable=AsyncMock) as mock_ahmia:
        mock_ahmia.return_value = [{"title": "Hidden Wiki", "url": "http://wiki.onion", "snippet": "Index"}]
        
        tools = register_ullr_tools(mock_mcp)
        tool = tools["dark_search"]
        
        set_context(YggContext(active_domain=Domain.ULLR))
        result = await tool(query="index")
        
        assert "Ahmia Dark Web Results" in result
        assert "wiki.onion" in result