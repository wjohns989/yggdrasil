import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from yggdrasil_mcp.core.context import YggContext, Domain, set_context
from yggdrasil_mcp.packs.ullr.tools import register_ullr_tools
from yggdrasil_mcp.packs.loki.tools import register_loki_tools
from mcp.server.fastmcp import FastMCP

@pytest.fixture
def mock_mcp():
    return FastMCP("Test")

@pytest.mark.asyncio
async def test_ullr_citation_pack(mock_mcp):
    with patch("yggdrasil_mcp.storage.vector.vector_store", new_callable=AsyncMock) as mock_vs:
        tools = register_ullr_tools(mock_mcp)
        cite_tool = tools["citation_pack"]
        
        set_context(YggContext(active_domain=Domain.ULLR))
        
        await cite_tool(task_name="test_task", sources=[{"title": "Test", "url": "http://test.com"}])
        
        mock_vs.add_text.assert_called_once()
        assert "test_task" in mock_vs.add_text.call_args[1]["identifier"]

@pytest.mark.asyncio
async def test_loki_self_audit(mock_mcp):
    from yggdrasil_mcp.storage.audit import audit_logger
    
    # Mock the database rows directly on the existing instance
    mock_db = MagicMock()
    mock_db["access_log"].rows = [
        {"action": "bridge", "resource_id": "secret", "domain": "kvasir", "risk_score": 0.9},
        {"action": "read", "resource_id": "info", "domain": "muninn", "risk_score": 0.1}
    ]
    
    with patch.object(audit_logger, "_db_instance", mock_db):
        tools = register_loki_tools(mock_mcp)
        audit_tool = tools["self_audit"]
        
        set_context(YggContext(active_domain=Domain.LOKI))
        
        result = await audit_tool(risk_threshold=0.5)
        assert "High-Risk Operations Detected (1)" in result
        assert "bridge" in result