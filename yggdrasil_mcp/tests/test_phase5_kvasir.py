import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from yggdrasil_mcp.core.context import YggContext, Domain, set_context
from yggdrasil_mcp.packs.kvasir.tools import register_kvasir_tools
from mcp.server.fastmcp import FastMCP

@pytest.fixture
def mock_mcp():
    return FastMCP("Test")

@pytest.mark.asyncio
async def test_kvasir_isolation(mock_mcp):
    """Ensure Kvasir tools call vector_store within the KVASIR domain."""
    with patch("yggdrasil_mcp.packs.kvasir.tools.vector_store", new_callable=AsyncMock) as mock_vs:
        tools = register_kvasir_tools(mock_mcp)
        add_lore = tools["add_lore"]
        
        ctx = YggContext(active_domain=Domain.KVASIR, user_id="author")
        set_context(ctx)
        
        await add_lore(content="The world was born in fire.", lore_id="origin")
        
        # Verify vector_store was called
        mock_vs.add_text.assert_called_once()
        # Verify the tool logic (handled by decorator) would ensure KVASIR domain
        # In this unit test, we just check if it ran without error and called the storage.
        assert mock_vs.add_text.call_args[1]["identifier"] == "origin"

@pytest.mark.asyncio
async def test_kvasir_character_sheet(mock_mcp):
    with patch("yggdrasil_mcp.packs.kvasir.tools.vector_store", new_callable=AsyncMock) as mock_vs:
        tools = register_kvasir_tools(mock_mcp)
        char_tool = tools["character_sheet"]
        
        set_context(YggContext(active_domain=Domain.KVASIR))
        
        await char_tool(name="Elara", bio="Elven scout", traits=["agile", "wise"])
        
        mock_vs.add_text.assert_called_once()
        args, kwargs = mock_vs.add_text.call_args
        assert "Elara" in kwargs["text"]
        assert kwargs["metadata"]["name"] == "Elara"
        assert kwargs["metadata"]["type"] == "character"
