import json
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import Domain
from yggdrasil_mcp.core.policy.models import Action, ResourceType
from yggdrasil_mcp.core.rpc import ygg_tool
from yggdrasil_mcp.providers.llm import llm_service
import logging

logger = logging.getLogger(__name__)

def register_mimir_tools(mcp: FastMCP):
    
    @ygg_tool(
        mcp=mcp, 
        name="mimir.route", 
        domain=Domain.MIMIR, 
        action=Action.READ, 
        resource_type=ResourceType.TOOL,
        description="Analyze a user instruction and generate a JSON plan determining the appropriate Yggdrasil domain and tool to use."
    )
    async def route(instruction: str) -> str:
        prompt = f"""
        You are Mimir, the intelligent router for the Yggdrasil MCP Suite.
        Analyze the following instruction and determine which capability pack (Domain) and action is most appropriate.
        
        Available Domains:
        - MUNINN: Coding memory and technical knowledge.
        - KVASIR: Narrative, worldbuilding, roleplay memory.
        - ULLR: Open web research and citation.
        - LOKI: Security analysis and OSINT.
        
        Instruction: "{instruction}"
        
        Respond ONLY with a JSON object in this format:
        {{
            "domain": "<SELECTED_DOMAIN_UPPERCASE>",
            "suggested_action": "<read|write|execute>",
            "rationale": "<Brief explanation>"
        }}
        """
        
        try:
            # We enforce JSON output structure in the prompt.
            # In a production setup with OpenAI SDK, we would use response_format={"type": "json_object"}
            # However, since we support local models (Ollama/LMStudio), we handle raw text and parse it.
            response = await llm_service.generate(prompt)
            # Find JSON block if wrapped in markdown
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]
                
            plan = json.loads(response.strip())
            return json.dumps(plan, indent=2)
        except Exception as e:
            logger.error(f"Routing failed: {e}")
            return json.dumps({
                "domain": "UNKNOWN",
                "suggested_action": "read",
                "rationale": f"Routing analysis failed due to error: {str(e)}"
            }, indent=2)

    @ygg_tool(
        mcp=mcp, 
        name="mimir.dispatch", 
        domain=Domain.MIMIR, 
        action=Action.EXECUTE, 
        resource_type=ResourceType.TOOL,
        description="Not currently implemented in Phase 3. Mimir dispatch requires MCP Call Tool capabilities."
    )
    async def dispatch(plan_json: str) -> str:
        return "Dispatch is a placeholder for future MCP multi-agent task execution."
