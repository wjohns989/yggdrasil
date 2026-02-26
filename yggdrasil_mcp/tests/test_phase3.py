import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from yggdrasil_mcp.core.context import YggContext, Domain, set_context
from yggdrasil_mcp.packs.muninn.tools import register_muninn_tools
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.storage.audit import audit_logger

@pytest.fixture
def mock_mcp():
    return FastMCP("Test")

@pytest.mark.asyncio
async def test_muninn_add_memory_policy_enforcement(mock_mcp, tmp_path):
    # Setup fresh audit DB for this test
    db_path = tmp_path / "audit.db"
    audit_logger._db_path = db_path
    audit_logger._db_instance = None # Force re-init
    
    with patch("yggdrasil_mcp.packs.muninn.tools.vector_store", new_callable=AsyncMock) as mock_vs:
        tools = register_muninn_tools(mock_mcp)
        add_memory_tool = tools["add_memory"]
        
        # 1. Test DENY: Kvasir trying to write to Muninn
        ctx_kvasir = YggContext(active_domain=Domain.KVASIR, user_id="test_user")
        set_context(ctx_kvasir)
        
        with pytest.raises(PermissionError, match="Access Denied"):
            await add_memory_tool(content="test", memory_id="1")
            
        # 2. Test ALLOW: Muninn trying to write to Muninn
        ctx_muninn = YggContext(active_domain=Domain.MUNINN, user_id="test_user")
        set_context(ctx_muninn)
        
        result = await add_memory_tool(content="test", memory_id="1")
        assert "Successfully added memory" in result
        mock_vs.upsert_text.assert_called_once()
        
        # Verify Audit Log
        rows = list(audit_logger.db["access_log"].rows)
        assert len(rows) == 2
        assert rows[0]["decision"] == "deny"
        assert rows[1]["decision"] == "allow"