import asyncio
import logging
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from yggdrasil_mcp.packs.ullr.ghost import ghost_network

logger = logging.getLogger(__name__)

class DarkWebSearch:
    """
    Lawful Dark Web intelligence gathering using Ahmia and direct .onion scraping.
    Operates strictly via Tor.
    """
    
    async def ahmia_search(self, query: str) -> List[Dict[str, str]]:
        """
        Search for hidden services via Ahmia.fi using native HTTP calls.
        """
        logger.info(f"Dark Web Search (Ahmia): '{query}'")
        
        # Ahmia search URL (clearnet proxy to dark web indexing)
        url = f"https://ahmia.fi/search/?q={query}"
        
        async with ghost_network.get_ghost_client() as client:
            try:
                resp = await client.get(url)
                resp.raise_for_status()
                
                soup = BeautifulSoup(resp.text, "html.parser")
                results = []
                
                # Ahmia result items are usually in li.result
                for item in soup.select("li.result"):
                    link_tag = item.select_one("a")
                    snippet_tag = item.select_one("p")
                    
                    if link_tag:
                        url_raw = link_tag.get("href")
                        # Extract the actual onion link from Ahmia redirect if necessary
                        # but usually Ahmia links are direct or /redirect?search_result=...
                        results.append({
                            "title": link_tag.get_text(strip=True),
                            "url": url_raw,
                            "snippet": snippet_tag.get_text(strip=True) if snippet_tag else ""
                        })
                
                return results[:10]
            except Exception as e:
                logger.error(f"Ahmia search failed: {e}")
                return []

    async def scrape_onion(self, url: str) -> Dict[str, Any]:
        """
        Directly scrape an .onion site using GhostNetwork.
        """
        if not url.endswith(".onion") and ".onion/" not in url:
            return {"error": "Invalid .onion URL"}

        async with ghost_network.get_ghost_client() as client:
            try:
                resp = await client.get(url)
                resp.raise_for_status()
                
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(resp.text, "html.parser")
                
                return {
                    "url": url,
                    "title": soup.title.string if soup.title else "No Title",
                    "text": soup.get_text(separator=" ", strip=True)[:5000] # Limit size
                }
            except Exception as e:
                logger.error(f"Onion scrape failed for {url}: {e}")
                return {"error": str(e)}

# Global instance
dark_search = DarkWebSearch()