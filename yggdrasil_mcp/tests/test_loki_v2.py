import pytest
import json
from unittest.mock import patch, MagicMock, AsyncMock
from yggdrasil_mcp.core.context import YggContext, Domain, set_context
from yggdrasil_mcp.packs.loki.tools import register_loki_tools
from mcp.server.fastmcp import FastMCP

@pytest.fixture
def mock_mcp():
    return FastMCP("Test")

@pytest.mark.asyncio
async def test_loki_audit_code_mock(mock_mcp):
    # Mock subprocess run for both Bandit and Semgrep
    with patch("asyncio.create_subprocess_exec") as mock_exec:
        # Mock Bandit JSON output
        mock_process = AsyncMock()
        mock_process.communicate.return_value = (b'{"results": [{"issue_text": "Hardcoded secret"}]}', b'')
        mock_process.returncode = 0
        mock_exec.return_value = mock_process
        
        tools = register_loki_tools(mock_mcp)
        audit_tool = tools["audit_code"]
        
        set_context(YggContext(active_domain=Domain.LOKI))
        
        result_json = await audit_tool(path=".")
        result = json.loads(result_json)
        
        assert "bandit" in result
        assert "semgrep" in result
        assert result["summary"]["status"] == "WARNING"

@pytest.mark.asyncio
async def test_loki_hunt_secrets(mock_mcp, tmp_path):
    # Create a fake secret file
    secret_file = tmp_path / "leaked.txt"
    secret_file.write_text("my key is sk-1234567890abcdef1234567890abcdef1234567890abcde1")
    
    from yggdrasil_mcp.packs.loki.secrets import SecretHunter
    hunter = SecretHunter(root_path=str(tmp_path))
    
    # We'll patch the global secret_hunter in tools.py
    with patch("yggdrasil_mcp.packs.loki.tools.secret_hunter", hunter):
        tools = register_loki_tools(mock_mcp)
        hunt_tool = tools["hunt_secrets"]
        
        set_context(YggContext(active_domain=Domain.LOKI))
        
        result_json = await hunt_tool()
        result = json.loads(result_json)
        
        assert result["count"] >= 1
        assert "OpenAI API Key" in result["findings"][0]["type"]

@pytest.mark.asyncio
async def test_loki_scan_network_mock(mock_mcp):
    with patch("socket.socket") as mock_socket:
        # Mock port 80 as open
        mock_instance = mock_socket.return_value.__enter__.return_value
        mock_instance.connect_ex.side_effect = lambda addr: 0 if addr[1] == 80 else 1
        
        tools = register_loki_tools(mock_mcp)
        scan_tool = tools["scan_network"]
        
        set_context(YggContext(active_domain=Domain.LOKI))
        
        result_json = await scan_tool(host="127.0.0.1")
        result = json.loads(result_json)
        
        assert 80 in result["open_ports"]
        assert 22 not in result["open_ports"]
