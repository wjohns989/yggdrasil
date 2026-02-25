from typing import Dict, Any
from pathlib import Path
from yggdrasil_mcp.providers.llm import llm_service
from yggdrasil_mcp.packs.loki.constants import DEFAULT_SCAN_PATH
import logging

logger = logging.getLogger(__name__)

class ThreatModeler:
    """
    LLM-driven threat modeling for the current workspace.
    """
    
    async def generate_report(self, path: str = DEFAULT_SCAN_PATH) -> str:
        # 1. Map the system
        structure = self._get_workspace_summary(path)
        
        # 2. Build the prompt
        prompt = f"""
        You are Loki, the Security Architect for Yggdrasil. 
        Perform a comprehensive Threat Model (STRIDE framework) for the following codebase structure.
        
        System Structure:
        {structure}
        
        Identify:
        - Spoofing risks
        - Tampering risks
        - Information Disclosure (secrets, PII)
        - Denial of Service vectors
        - Elevation of Privilege opportunities
        
        Also, look for logical or relational inaccuracies in the architecture that could lead to systemic failure.
        
        Return a detailed security report in Markdown format.
        """
        
        logger.info("Generating intelligent threat model...")
        return await llm_service.generate(prompt)

    def _get_workspace_summary(self, path: str) -> str:
        root = Path(path)
        summary = []
        for p in root.glob("*"):
            if p.is_dir() and not p.name.startswith("."):
                summary.append(f"- [DIR] {p.name}")
                # Depth 2
                for sub in p.glob("*"):
                    if sub.is_file():
                        summary.append(f"  - [FILE] {sub.name}")
            elif p.is_file():
                summary.append(f"- [FILE] {p.name}")
        return "\\n".join(summary[:50]) # Limit to avoid context blowup

# Global instance
threat_modeler = ThreatModeler()