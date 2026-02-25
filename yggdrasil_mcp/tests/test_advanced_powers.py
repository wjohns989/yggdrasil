import pytest
import json
from unittest.mock import patch, MagicMock, AsyncMock
from yggdrasil_mcp.core.context import YggContext, Domain, set_context
from yggdrasil_mcp.packs.ullr.tools import register_ullr_tools
from yggdrasil_mcp.packs.loki.tools import register_loki_tools
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.bus import bus

@pytest.fixture
def mock_mcp():
    return FastMCP("Test")

@pytest.mark.asyncio
async def test_ullr_to_loki_handoff(mock_mcp):
    """
    Test the bridge logic where Ullr hands off a target to Loki via the Event Bus.
    """
    # 1. Register tools
    ullr_tools = register_ullr_tools(mock_mcp)
    loki_tools = register_loki_tools(mock_mcp) # This subscribes Loki to the bus
    
    handoff_tool = ullr_tools["handoff_to_loki"]
    
    # 2. Mock Loki's stealth scanner to verify it was called
    with patch("yggdrasil_mcp.packs.loki.tools.stealth_scanner.fingerprint_osint_target", new_callable=AsyncMock) as mock_fingerprint:
        
        set_context(YggContext(active_domain=Domain.ULLR))
        
        # 3. Trigger handoff
        result = await handoff_tool(target_type="ip", value="1.2.3.4")
        
        assert "handed off" in result
        
        # 4. Give event bus a moment to process (since handlers are async tasks)
        # Note: Our bus implementation uses asyncio.gather, so it should be deterministic.
        # Wait for the handler to complete.
        
        mock_fingerprint.assert_called_once_with({"type": "ip", "value": "1.2.3.4"})

@pytest.mark.asyncio
async def test_visual_search_mock(mock_mcp):
    with patch("yggdrasil_mcp.packs.ullr.tools.visual_intel.yandex_reverse_search", new_callable=AsyncMock) as mock_search:
        mock_search.return_value = [{"title": "Profile", "url": "http://fb.com/user"}]
        
        tools = register_ullr_tools(mock_mcp)
        tool = tools["visual_search"]
        
        set_context(YggContext(active_domain=Domain.ULLR))
        result = await tool(image_url="http://site.com/img.jpg")
        
        assert "Profile" in result
        mock_search.assert_called_once()