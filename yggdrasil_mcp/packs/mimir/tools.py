import json
import time
import httpx
from typing import Optional, List, Dict, Any
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.core.policy.redaction import redaction_engine
from yggdrasil_mcp.packs.interop.models import IRPEnvelope, IRPResponse
from yggdrasil_mcp.packs.interop.adapters.cli import ADAPTERS
from yggdrasil_mcp.providers.llm import llm_service
from yggdrasil_mcp.packs.ullr.intelligence import intel_correlator
import logging

logger = logging.getLogger(__name__)

def register_mimir_tools(mcp: FastMCP):
    
    @ygg_tool(
        mcp=mcp, 
        name="mimir.route", 
        domain=Domain.MIMIR, 
        action=Action.READ, 
        resource_type=ResourceType.TOOL,
        description="Analyze instruction and determine appropriate Domain/Pack."
    )
    async def route(instruction: str) -> str:
        prompt = f"Analyze: '{instruction}'. Respond ONLY JSON: {{\"domain\": \"...\", \"suggested_action\": \"...\", \"rationale\": \"...\"}}"
        try:
            response = await llm_service.generate(prompt)
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            plan = json.loads(response.strip())
            return json.dumps(plan, indent=2)
        except Exception as e:
            return json.dumps({"domain": "UNKNOWN", "error": str(e)})

    @ygg_tool(
        mcp=mcp, 
        name="mimir.relay", 
        domain=Domain.MIMIR, 
        action=Action.BRIDGE, 
        resource_type=ResourceType.TOOL,
        description="Relay instruction to another agent (Claude, Codex, Gemini) via IRP/1."
    )
    async def relay(envelope_json: str) -> str:
        try:
            data = json.loads(envelope_json)
            envelope = IRPEnvelope(**data)
        except Exception as e:
            return IRPResponse(irp_id="unknown", status="error", provider="mimir", output=str(e)).model_dump_json()

        if envelope.hop.count >= envelope.hop.max:
            return IRPResponse(irp_id=envelope.id, status="error", provider="mimir", output="Hop limit exceeded.").model_dump_json()

        target = envelope.to.target
        if target == "auto":
            target = envelope.to.candidates[0] if envelope.to.candidates else "claude"

        if target in envelope.hop.path:
            return IRPResponse(irp_id=envelope.id, status="error", provider="mimir", output=f"Relay loop: {target}").model_dump_json()

        if target not in ADAPTERS:
            return IRPResponse(irp_id=envelope.id, status="error", provider="mimir", output=f"Unsupported: {target}").model_dump_json()

        adapter = ADAPTERS[target]
        raw_prompt = envelope.request.instruction
        for input_item in envelope.request.inputs:
            raw_prompt += f"\n\n--- {input_item.name} ---\n{input_item.content}"

        prompt = redaction_engine.redact(raw_prompt) if envelope.policy.redaction != "off" else raw_prompt
        start_time = time.time()
        result = await adapter.generate(prompt[:envelope.policy.max_prompt_chars])
        
        return IRPResponse(
            irp_id=envelope.id,
            status="ok" if result["status"] == "ok" else "error",
            provider=target,
            output=result["output"][:envelope.policy.max_output_chars],
            metrics={"latency_ms": int((time.time() - start_time) * 1000)}
        ).model_dump_json()

    @ygg_tool(
        mcp=mcp, 
        name="mimir.dead_web_search", 
        domain=Domain.MIMIR, 
        action=Action.READ, 
        resource_type=ResourceType.NETWORK,
        description="Search for archived/deleted versions of a webpage using the Wayback Machine."
    )
    async def dead_web_search(url: str) -> str:
        api_url = f"https://archive.org/wayback/available?url={url}"
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.get(api_url)
                data = resp.json()
                snapshots = data.get("archived_snapshots", {})
                if not snapshots:
                    return f"No archived snapshots found for {url}."
                
                closest = snapshots.get("closest", {})
                return json.dumps({
                    "url": url,
                    "archived_url": closest.get("url"),
                    "timestamp": closest.get("timestamp"),
                    "available": closest.get("available")
                }, indent=2)
            except Exception as e:
                return f"Archival search failed: {str(e)}"

    @ygg_tool(
        mcp=mcp, 
        name="mimir.total_recall", 
        domain=Domain.MIMIR, 
        action=Action.READ, 
        resource_type=ResourceType.TOOL,
        description="Comprehensive 'Total Information Awareness' report on an individual/entity."
    )
    async def total_recall(target: str) -> str:
        # Orchestrate Ullr Ghost Recon + Breach Check
        report = await intel_correlator.comprehensive_investigation(target)
        return json.dumps(report, indent=2)

    return {
        "route": route,
        "relay": relay,
        "dead_web_search": dead_web_search,
        "total_recall": total_recall
    }
