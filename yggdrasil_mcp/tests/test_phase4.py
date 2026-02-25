import pytest
import json
from unittest.mock import patch, AsyncMock
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.policy.redaction import redaction_engine
from yggdrasil_mcp.packs.interop.tools import register_interop_tools
from yggdrasil_mcp.packs.interop.models import IRPEnvelope
from yggdrasil_mcp.storage.audit import audit_logger

def test_redaction_engine():
    # Test OpenAI Key
    text = "Here is my key: sk-1234567890abcdef1234567890abcdef1234567890"
    redacted = redaction_engine.redact(text)
    assert "sk-" not in redacted
    assert "[REDACTED:OPENAI_KEY]" in redacted

    # Test Generic API Key
    text2 = "API_KEY=ABCDEFG1234567890XYZ123"
    redacted2 = redaction_engine.redact(text2)
    assert "ABCDEFG1234567890XYZ123" not in redacted2
    assert "API_KEY=[REDACTED]" in redacted2

@pytest.fixture
def mock_mcp():
    return FastMCP("Test")

@pytest.mark.asyncio
async def test_interop_relay_hop_limit(mock_mcp, tmp_path):
    # Setup fresh audit DB for this test
    db_path = tmp_path / "audit.db"
    audit_logger._db_path = db_path
    audit_logger._db_instance = None # Force re-init
    
    tools = register_interop_tools(mock_mcp)
    relay_tool = tools["relay"]
            
    assert relay_tool is not None
    
    # Create an envelope that has hit its hop limit
    envelope = {
        "irp": "1.0",
        "id": "test_1",
        "ts": "2026-02-24T00:00:00Z",
        "from": {"system": "sys", "instance": "local", "user_id": "test"},
        "to": {"target": "claude"},
        "mode": "A",
        "hop": {"count": 2, "max": 2, "path": ["muninn", "claude"]},
        "policy": {"tools": "forbidden", "network": "forbidden", "redaction": "strict"},
        "request": {
            "instruction": "Hello",
            "inputs": [],
            "response_format": {"type": "text"}
        }
    }
    
    # The tool decorators enforce Context/Policy, but in a raw test without setup,
    # the Policy Engine might DENY since we didn't mock a Bridge Token.
    # However, for `interop.relay`, we expect it to be callable by the System or via proper routing.
    # Let's mock `policy_engine.enforce` to always ALLOW for this specific tool test, 
    # as we already tested the policy engine in Phase 1 & 3.
    with patch("yggdrasil_mcp.core.rpc.policy_engine.enforce") as mock_enforce:
        from yggdrasil_mcp.core.policy.models import PolicyResult, Decision
        mock_enforce.return_value = PolicyResult(decision=Decision.ALLOW, reason="Test")
        
        result_json = await relay_tool(json.dumps(envelope))
        result = json.loads(result_json)
        
        assert result["status"] == "error"
        assert "Hop limit exceeded" in result["output"]

@pytest.mark.asyncio
async def test_interop_relay_success(mock_mcp):
    tools = register_interop_tools(mock_mcp)
    relay_tool = tools["relay"]
    
    envelope = {
        "irp": "1.0",
        "id": "test_2",
        "ts": "2026-02-24T00:00:00Z",
        "from": {"system": "sys", "instance": "local", "user_id": "test"},
        "to": {"target": "claude"},
        "mode": "A",
        "hop": {"count": 0, "max": 2, "path": []},
        "policy": {"tools": "forbidden", "network": "forbidden", "redaction": "strict"},
        "request": {
            "instruction": "Hello sk-1234567890abcdef1234567890abcdef1234567890",
            "inputs": [],
            "response_format": {"type": "text"}
        }
    }
    
    with patch("yggdrasil_mcp.core.rpc.policy_engine.enforce") as mock_enforce:
        from yggdrasil_mcp.core.policy.models import PolicyResult, Decision
        mock_enforce.return_value = PolicyResult(decision=Decision.ALLOW, reason="Test")
        
        # Mock the CLI adapter
        with patch("yggdrasil_mcp.packs.interop.adapters.cli.ClaudeAdapter.generate", new_callable=AsyncMock) as mock_generate:
            mock_generate.return_value = {"status": "ok", "output": "Hello Human"}
            
            result_json = await relay_tool(json.dumps(envelope))
            result = json.loads(result_json)
            
            assert result["status"] == "ok"
            assert result["output"] == "Hello Human"
            
            # Verify redaction happened before adapter was called
            called_prompt = mock_generate.call_args[0][0]
            assert "sk-" not in called_prompt
            assert "[REDACTED:OPENAI_KEY]" in called_prompt

@pytest.mark.asyncio
async def test_interop_relay_loop_detection(mock_mcp):
    tools = register_interop_tools(mock_mcp)
    relay_tool = tools["relay"]
    
    envelope = {
        "irp": "1.0",
        "id": "test_loop",
        "ts": "2026-02-24T00:00:00Z",
        "from": {"system": "sys", "instance": "local", "user_id": "test"},
        "to": {"target": "claude"},
        "mode": "A",
        "hop": {"count": 1, "max": 5, "path": ["claude"]}, # Claude already visited
        "policy": {"tools": "forbidden", "network": "forbidden", "redaction": "strict"},
        "request": {
            "instruction": "Hello",
            "inputs": [],
            "response_format": {"type": "text"}
        }
    }
    
    with patch("yggdrasil_mcp.core.rpc.policy_engine.enforce") as mock_enforce:
        from yggdrasil_mcp.core.policy.models import PolicyResult, Decision
        mock_enforce.return_value = PolicyResult(decision=Decision.ALLOW, reason="Test")
        
        result_json = await relay_tool(json.dumps(envelope))
        result = json.loads(result_json)
        
        assert result["status"] == "error"
        assert "Relay loop detected" in result["output"]

def test_ansi_stripping():
    from yggdrasil_mcp.packs.interop.adapters.cli import CLIAdapter
    adapter = CLIAdapter()
    raw_text = "\x1b[31mRed Text\x1b[0m and \x1b[1mBold\x1b[0m"
    clean_text = adapter._strip_ansi(raw_text)
    assert clean_text == "Red Text and Bold"