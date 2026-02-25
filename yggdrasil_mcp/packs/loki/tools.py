import json
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.packs.loki.sast import loki_sast
from yggdrasil_mcp.packs.loki.network import network_scanner
from yggdrasil_mcp.packs.loki.secrets import secret_hunter
from yggdrasil_mcp.packs.loki.intelligence import threat_modeler
from yggdrasil_mcp.packs.loki.stealth import stealth_scanner
from yggdrasil_mcp.packs.loki.shadow import shadow_recon
from yggdrasil_mcp.packs.loki.vulnerabilities import vuln_analyzer
from yggdrasil_mcp.packs.loki.breach_analysis import leak_parser
from yggdrasil_mcp.storage.audit import audit_logger
from yggdrasil_mcp.core.bus import bus, Event
import asyncio
import logging
from typing import List

logger = logging.getLogger(__name__)

def register_loki_tools(mcp: FastMCP):
    
    # Event Subscriber: Auto-recon on handoff
    async def on_target_handoff(event: Event):
        target_type = event.payload.get("target_type")
        value = event.payload.get("value")
        logger.info(f"Loki Shadow Protocol: Auto-recon triggered for {target_type}='{value}'")
        
        if target_type in ["ip", "domain"]:
            # Trigger untraceable shadow recon in background
            ports = [22, 80, 443, 8080]
            await shadow_recon.stealth_version_scan(value, ports)

    bus.subscribe("ullr.target_handoff", on_target_handoff)

    @ygg_tool(
        mcp=mcp, 
        name="loki.audit_code", 
        domain=Domain.LOKI, 
        action=Action.READ, 
        resource_type=ResourceType.FILE,
        description="Comprehensive SAST audit using Bandit and Semgrep."
    )
    async def audit_code(path: str = ".") -> str:
        results = await loki_sast.audit_codebase(path)
        return json.dumps(results, indent=2)

    @ygg_tool(
        mcp=mcp, 
        name="loki.hunt_secrets", 
        domain=Domain.LOKI, 
        action=Action.READ, 
        resource_type=ResourceType.FILE,
        description="Scan the current workspace for leaked secrets, keys, and tokens."
    )
    async def hunt_secrets() -> str:
        findings = secret_hunter.scan()
        if not findings:
            return "No secrets detected in the workspace."
        return json.dumps({"findings": findings, "count": len(findings)}, indent=2)

    @ygg_tool(
        mcp=mcp, 
        name="loki.scan_network", 
        domain=Domain.LOKI, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Scan a host for open ports."
    )
    async def scan_network(host: str) -> str:
        open_ports = network_scanner.scan_ports(host)
        return json.dumps({"host": host, "open_ports": open_ports}, indent=2)

    @ygg_tool(
        mcp=mcp, 
        name="loki.generate_threat_model", 
        domain=Domain.LOKI, 
        action=Action.READ, 
        resource_type=ResourceType.TOOL,
        description="Generate an intelligent threat model for the current codebase using the local LLM."
    )
    async def generate_threat_model() -> str:
        return await threat_modeler.generate_report()

    @ygg_tool(
        mcp=mcp, 
        name="loki.stealth_recon", 
        domain=Domain.LOKI, 
        action=Action.EXECUTE, 
        resource_type=ResourceType.NETWORK,
        description="Perform a discrete and untraceable vulnerability check on a target (IP or Domain)."
    )
    async def stealth_recon(target_type: str, value: str) -> str:
        return await stealth_scanner.fingerprint_osint_target({"type": target_type, "value": value})

    @ygg_tool(
        mcp=mcp, 
        name="loki.shadow_recon", 
        domain=Domain.LOKI, 
        action=Action.EXECUTE, 
        resource_type=ResourceType.NETWORK,
        description="Perform a discrete and untraceable service version detection via Tor."
    )
    async def shadow_recon_tool(target: str, ports: List[int]) -> str:
        results = await shadow_recon.stealth_version_scan(target, ports)
        if not results:
            return "No banners could be grabbed stealthily."
        
        # Correlate with CVEs
        report = [f"### Shadow Recon Report for {target}"]
        for r in results:
            cves = await vuln_analyzer.match_banner_to_cve(r["banner"])
            report.append(f"- **Port {r['port']}**: {r['banner']}")
            if cves:
                report.append(f"  - *Potential CVEs*: {', '.join([c['cve_id'] for c in cves])}")
                
        return "\n".join(report)

    @ygg_tool(
        mcp=mcp, 
        name="loki.parse_leaks_sovereign", 
        domain=Domain.LOKI, 
        action=Action.READ, 
        resource_type=ResourceType.FILE,
        description="Search through local raw data breach dumps without external APIs."
    )
    async def parse_leaks_sovereign(pattern: str, dump_dir: str) -> str:
        findings = leak_parser.search_local_dumps(pattern, dump_dir)
        if not findings:
            return f"No records found for pattern '{pattern}' in local dumps."
        return json.dumps(findings, indent=2)

    @ygg_tool(
        mcp=mcp, 
        name="loki.probe_vulnerability", 
        domain=Domain.LOKI, 
        action=Action.EXECUTE, 
        resource_type=ResourceType.NETWORK,
        description="Perform a discrete SQLi/XSS probe on a target URL."
    )
    async def probe_vulnerability(url: str, param: str) -> str:
        result = await vuln_analyzer.probe_web_sqli(url, param)
        return json.dumps(result, indent=2)

    @ygg_tool(
        mcp=mcp, 
        name="loki.scan_deps", 
        domain=Domain.LOKI, 
        action=Action.EXECUTE, 
        resource_type=ResourceType.FILE,
        description="Scan Python dependencies for vulnerabilities."
    )
    async def scan_deps() -> str:
        # Original implementation preserved
        try:
            process = await asyncio.create_subprocess_exec(
                "pip-audit", "--format", "json",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            if process.returncode != 0 and b"not found" in stderr:
                return "pip-audit not found. Please install it with 'pip install pip-audit'."
            return f"Loki Dependency Scan: {stdout.decode()[:500]}..."
        except Exception as e:
            return f"Scan failed: {str(e)}"

    @ygg_tool(
        mcp=mcp, 
        name="loki.self_audit", 
        domain=Domain.LOKI, 
        action=Action.READ, 
        resource_type=ResourceType.TOOL,
        description="Audit access logs for high-risk decisions."
    )
    async def self_audit(risk_threshold: float = 0.7) -> str:
        rows = list(audit_logger.db["access_log"].rows)
        high_risk = [r for r in rows if r.get("risk_score", 0) >= risk_threshold]
        if not high_risk:
            return f"Self-Audit: No operations found above threshold {risk_threshold}."
        formatted = [f"### High-Risk Operations Detected ({len(high_risk)}):"]
        for r in high_risk[:10]:
            formatted.append(f"- **Action**: {r['action']} on {r['resource_id']} | Score: {r['risk_score']}")
        return "\n".join(formatted)

    return {
        "audit_code": audit_code,
        "hunt_secrets": hunt_secrets,
        "scan_network": scan_network,
        "generate_threat_model": generate_threat_model,
        "stealth_recon": stealth_recon,
        "shadow_recon": shadow_recon_tool,
        "parse_leaks_sovereign": parse_leaks_sovereign,
        "probe_vulnerability": probe_vulnerability,
        "scan_deps": scan_deps,
        "self_audit": self_audit
    }