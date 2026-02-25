import json
import logging
from typing import List, Dict, Any
from yggdrasil_mcp.packs.ullr.engine import ullr_engine
from yggdrasil_mcp.packs.ullr.osint import osint_provider
from yggdrasil_mcp.packs.ullr.darkweb import dark_search
from yggdrasil_mcp.packs.ullr.visual import visual_intel
from yggdrasil_mcp.packs.ullr.scrapers.yandex import yandex_sota
from yggdrasil_mcp.packs.ullr.scrapers.social import social_sota
from yggdrasil_mcp.packs.ullr.metadata import metadata_analyzer, visual_fingerprinter
from yggdrasil_mcp.providers.llm import llm_service
import asyncio
import httpx

logger = logging.getLogger(__name__)

class IntelligenceCorrelator:
    """
    Orchestrates deep search, OSINT, and Dark Web packs to build target profiles.
    Follows 'Total Information Awareness' patterns.
    """
    
    async def analyze_image_target(self, image_data: bytes) -> Dict[str, Any]:
        """
        SOTA multi-stage image pivot:
        1. Extract EXIF/Metadata.
        2. Generate pHash.
        3. Reverse Search (Yandex SOTA).
        4. Correlate with known identities.
        """
        # 1. Metadata
        exif = metadata_analyzer.extract_from_bytes(image_data)
        phash = visual_fingerprinter.generate_phash(image_data)
        
        # 2. Reverse Search (Requires a public URL, so we'd normally upload to a temporary host)
        # For this logic, we assume we have a way to search or we use the phash against local DB.
        
        return {
            "metadata": exif,
            "phash": phash,
            "analysis_ready": True
        }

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
        
        CRITICAL: If any metadata or hardware IDs are found, follow the pivot path.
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