import json
import time
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.core.policy.redaction import redaction_engine
from yggdrasil_mcp.packs.interop.models import IRPEnvelope, IRPResponse
from yggdrasil_mcp.packs.interop.adapters.cli import ADAPTERS
import logging

logger = logging.getLogger(__name__)

def register_interop_tools(mcp: FastMCP):
    
    @ygg_tool(
        mcp=mcp, 
        name="interop.relay", 
        domain=Domain.INTEROP, 
        action=Action.BRIDGE, 
        resource_type=ResourceType.TOOL,
        description="Relay an instruction to another AI agent (Claude, Codex, Gemini) via IRP/1."
    )
    async def relay(envelope_json: str) -> str:
        try:
            # 1. Parse and validate Envelope
            data = json.loads(envelope_json)
            envelope = IRPEnvelope(**data)
        except Exception as e:
            logger.error(f"Invalid IRP Envelope: {e}")
            return IRPResponse(
                irp_id="unknown", 
                status="error", 
                provider="muninn", 
                output=f"Validation failed: {str(e)}"
            ).model_dump_json()

        # 2. Enforce Hop Limit and Loop Detection
        if envelope.hop.count >= envelope.hop.max:
            return IRPResponse(
                irp_id=envelope.id, 
                status="error", 
                provider="muninn", 
                output="Hop limit exceeded."
            ).model_dump_json()

        target = envelope.to.target
        if target == "auto":
            # Very simplistic routing for Phase 4: pick first candidate or default to claude
            target = envelope.to.candidates[0] if envelope.to.candidates else "claude"

        if target in envelope.hop.path:
            return IRPResponse(
                irp_id=envelope.id,
                status="error",
                provider="muninn",
                output=f"Relay loop detected: '{target}' already visited."
            ).model_dump_json()

        if target not in ADAPTERS:
            return IRPResponse(
                irp_id=envelope.id, 
                status="error", 
                provider="muninn", 
                output=f"Target adapter '{target}' not supported."
            ).model_dump_json()

        adapter = ADAPTERS[target]

        # 4. Construct and Redact Prompt
        raw_prompt = envelope.request.instruction
        for input_item in envelope.request.inputs:
            raw_prompt += f"\n\n--- {input_item.name or 'Input'} ---\n{input_item.content}"

        if envelope.policy.redaction in ["strict", "balanced"]:
            prompt = redaction_engine.redact(raw_prompt)
        else:
            prompt = raw_prompt

        # Truncate to max chars
        prompt = prompt[:envelope.policy.max_prompt_chars]

        # 5. Execute
        start_time = time.time()
        logger.info(f"Relaying to {target} (Hop {envelope.hop.count + 1}/{envelope.hop.max})")
        
        result = await adapter.generate(prompt)
        
        latency = int((time.time() - start_time) * 1000)

        # 6. Return IRP Response
        return IRPResponse(
            irp_id=envelope.id,
            status="ok" if result["status"] == "ok" else "error",
            provider=target,
            output=result["output"][:envelope.policy.max_output_chars],
            metrics={"latency_ms": latency}
        ).model_dump_json()

    return {
        "relay": relay
    }