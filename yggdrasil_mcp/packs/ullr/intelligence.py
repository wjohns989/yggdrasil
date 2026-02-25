import json
import logging
from typing import List, Dict, Any
from yggdrasil_mcp.packs.ullr.engine import ullr_engine
from yggdrasil_mcp.packs.ullr.osint import osint_provider
from yggdrasil_mcp.packs.ullr.darkweb import dark_search
from yggdrasil_mcp.packs.ullr.visual import visual_intel
from yggdrasil_mcp.providers.llm import llm_service

logger = logging.getLogger(__name__)

class IntelligenceCorrelator:
    """
    Orchestrates deep search, OSINT, and Dark Web packs to build target profiles.
    Follows 'Total Information Awareness' patterns.
    """
    
    async def comprehensive_investigation(self, query: str) -> Dict[str, Any]:
        """
        Runs a full-spectrum search across Surface, Deep, and Dark web.
        """
        logger.info(f"Starting Comprehensive Investigation for: {query}")
        
        # 1. Parallel collection
        import asyncio
        tasks = [
            ullr_engine.search(query, limit=5),
            osint_provider.find_user(query) if " " not in query else asyncio.sleep(0, result=[]),
            dark_search.ahmia_search(query),
        ]
        
        results = await asyncio.gather(*tasks)
        
        surface_web = results[0]
        social_profiles = results[1]
        dark_web = results[2]
        
        # 2. Synthesis via local LLM
        analysis_prompt = f"""
        Analyze the following OSINT data for the target: "{query}"
        
        Surface Web: {json.dumps(surface_web[:3])}
        Social Hits: {json.dumps(social_profiles)}
        Dark Web: {json.dumps(dark_web[:3])}
        
        Synthesize these findings into a 'Total Information Awareness' report.
        Highlight correlations (e.g., same username on dark web and social).
        Note any high-value targets for Loki vulnerability checking.
        """
        
        summary = await llm_service.generate(analysis_prompt)
        
        return {
            "query": query,
            "surface_web_count": len(surface_web),
            "social_hits": social_profiles,
            "dark_web_hits": len(dark_web),
            "intelligence_summary": summary
        }

# Global instance
intel_correlator = IntelligenceCorrelator()
