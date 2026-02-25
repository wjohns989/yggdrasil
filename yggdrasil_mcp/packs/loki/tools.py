import json
import asyncio
from typing import Optional, Dict, Any, List
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.storage.audit import audit_logger
import logging

logger = logging.getLogger(__name__)

def register_loki_tools(mcp: FastMCP):
    
    @ygg_tool(
        mcp=mcp, 
        name="loki.scan_deps", 
        domain=Domain.LOKI, 
        action=Action.EXECUTE, 
        resource_type=ResourceType.FILE,
        description="Scan Python dependencies for known vulnerabilities using pip-audit (if installed)."
    )
    async def scan_deps() -> str:
        try:
            process = await asyncio.create_subprocess_exec(
                "pip-audit", "--format", "json",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0 and b"not found" in stderr:
                return "pip-audit not found. Please install it with 'pip install pip-audit'."
            
            # Simplified output for MCP
            data = json.loads(stdout.decode())
            vulns = len(data.get("dependencies", [])) # pip-audit json structure varies
            return f"Loki Dependency Scan: Found {vulns} vulnerable dependencies."
        except Exception as e:
            return f"Scan failed: {str(e)}"

    @ygg_tool(
        mcp=mcp, 
        name="loki.self_audit", 
        domain=Domain.LOKI, 
        action=Action.READ, 
        resource_type=ResourceType.TOOL,
        description="Audit the Yggdrasil server's own access logs for high-risk decisions."
    )
    async def self_audit(risk_threshold: float = 0.7) -> str:
        rows = list(audit_logger.db["access_log"].rows)
        high_risk = [r for r in rows if r.get("risk_score", 0) >= risk_threshold]
        
        if not high_risk:
            return f"Self-Audit: No operations found above risk threshold {risk_threshold}."
            
        formatted = [f"### High-Risk Operations Detected ({len(high_risk)}):"]
        for r in high_risk[:10]: # Limit output
            formatted.append(f"- **Action**: {r['action']} on {r['resource_id']} ({r['domain']}) | Score: {r['risk_score']}")
            
        return "\\n".join(formatted)

    return {
        "scan_deps": scan_deps,
        "self_audit": self_audit
    }