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
async def test_loki_shadow_recon_mock(mock_mcp):
    with patch("socks.socksocket") as mock_socks:
        # Mock SOCKS5 success and banner
        mock_instance = mock_socks.return_value
        mock_instance.recv.return_value = b"SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.1"
        
        # Mock LLM for CVE matching
        with patch("yggdrasil_mcp.providers.llm.llm_service.generate", new_callable=AsyncMock) as mock_llm:
            mock_llm.return_value = json.dumps([{"cve_id": "CVE-2023-1234", "description": "SSH Vuln"}])
            
            tools = register_loki_tools(mock_mcp)
            shadow_tool = tools["shadow_recon"]
            
            set_context(YggContext(active_domain=Domain.LOKI))
            
            result = await shadow_tool(target="1.2.3.4", ports=[22])
            
            assert "Shadow Recon Report" in result
            assert "OpenSSH_8.9p1" in result
            assert "CVE-2023-1234" in result

@pytest.mark.asyncio
async def test_loki_sovereign_leak_parser(mock_mcp, tmp_path):
    # Create a dummy leak file
    leak_file = tmp_path / "dump.txt"
    leak_file.write_text("user@target.com:password123\nadmin@sys.net:secret")
    
    tools = register_loki_tools(mock_mcp)
    parse_tool = tools["parse_leaks_sovereign"]
    
    set_context(YggContext(active_domain=Domain.LOKI))
    
    result_json = await parse_tool(pattern="user@target.com", dump_dir=str(tmp_path))
    result = json.loads(result_json)
    
    assert len(result) == 1
    assert "user@target.com:password123" in result[0]["snippet"]