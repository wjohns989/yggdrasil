import asyncio
import json
import logging
from typing import List, Dict, Any, Optional
from duckduckgo_search import DDGS
import trafilatura
from yggdrasil_mcp.packs.ullr.opsec import opsec
from yggdrasil_mcp.core.bus import bus, Event
from uuid import uuid4

logger = logging.getLogger(__name__)

class SovereignSearch:
    """
    Sovereign Search Engine using DuckDuckGo (API-less) and Trafilatura.
    """
    def __init__(self):
        self._proxy = opsec.get_proxy()

    async def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Perform a text search via DuckDuckGo.
        """
        logger.info(f"Sovereign Search Query: '{query}' (limit={limit})")
        
        # DDGS is synchronous, we run in thread pool
        loop = asyncio.get_event_loop()
        def _exec_search():
            with DDGS(proxies=self._proxy) as ddgs:
                return list(ddgs.text(query, max_results=limit))
        
        try:
            results = await loop.run_in_executor(None, _exec_search)
            return results
        except Exception as e:
            logger.error(f"DDGS Search failed: {e}")
            return []

    async def extract_content(self, url: str) -> Optional[str]:
        """
        Extract clean main content from a URL.
        """
        logger.debug(f"Extracting content from: {url}")
        
        loop = asyncio.get_event_loop()
        def _exec_extract():
            # Trafilatura fetch supports proxy via environment or config, 
            # but we can also download manually and pass to extract.
            downloaded = trafilatura.fetch_url(url)
            if downloaded:
                return trafilatura.extract(downloaded, output_format="markdown", include_links=True)
            return None

        try:
            content = await loop.run_in_executor(None, _exec_extract)
            return content
        except Exception as e:
            logger.warning(f"Content extraction failed for {url}: {e}")
            return None

    async def deep_research(self, query: str, limit: int = 3) -> str:
        """
        Performs search and full content extraction for top results.
        Publishes 'research_completed' event.
        """
        search_results = await self.search(query, limit=limit)
        if not search_results:
            return "No results found."

        full_intelligence = []
        for i, res in enumerate(search_results):
            url = res.get("href")
            title = res.get("title")
            snippet = res.get("body")
            
            content = await self.extract_content(url)
            
            intelligence_block = f"### [{i+1}] {title}\nURL: {url}\nSnippet: {snippet}\n\n"
            if content:
                intelligence_block += f"Full Content Excerpt:\n{content[:2000]}..."
            else:
                intelligence_block += "Full content extraction failed."
            
            full_intelligence.append(intelligence_block)

        final_report = "\n\n---\n\n".join(full_intelligence)
        
        # Publish event for other packs (e.g. Muninn can ingest this)
        await bus.publish(Event(
            id=str(uuid4()),
            type="ullr.research_completed",
            source="ullr",
            payload={
                "query": query,
                "result_count": len(search_results),
                "summary": final_report[:500]
            }
        ))
        
        return final_report

# Global instance
ullr_engine = SovereignSearch()