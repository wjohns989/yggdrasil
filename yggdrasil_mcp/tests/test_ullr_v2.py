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
async def test_ullr_deep_research_flow(mock_mcp):
    # Mock DDGS and Trafilatura
    with patch("yggdrasil_mcp.packs.ullr.engine.DDGS") as mock_ddgs, \
         patch("yggdrasil_mcp.packs.ullr.engine.trafilatura") as mock_traf:
        
        # Setup mock search results
        mock_ddgs.return_value.__enter__.return_value.text.return_value = [
            {"title": "Result 1", "href": "http://site1.com", "body": "Snippet 1"}
        ]
        
        # Setup mock extraction
        mock_traf.fetch_url.return_value = "<html>body</html>"
        mock_traf.extract.return_value = "Cleaned Content"
        
        tools = register_ullr_tools(mock_mcp)
        research_tool = tools["deep_research"]
        
        set_context(YggContext(active_domain=Domain.ULLR))
        
        result = await research_tool(query="test", limit=1)
        
        assert "Result 1" in result
        assert "Cleaned Content" in result
        mock_traf.extract.assert_called_once()

@pytest.mark.asyncio
async def test_ullr_osint_user(mock_mcp):
    with patch("httpx.AsyncClient.get") as mock_get:
        # Mock a hit on GitHub
        mock_get.return_value = MagicMock(status_code=200, text="User profile page")
        
        tools = register_ullr_tools(mock_mcp)
        osint_tool = tools["osint_user"]
        
        set_context(YggContext(active_domain=Domain.ULLR))
        
        # We'll mock the _check_platform to avoid many parallel requests in test
        with patch("yggdrasil_mcp.packs.ullr.osint.OSINTProvider._check_platform") as mock_check:
            mock_check.return_value = {"platform": "GitHub", "url": "...", "found": True}
            
            result = await osint_tool(username="testuser")
            assert "GitHub" in result
            assert "testuser" in result