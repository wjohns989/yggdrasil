import logging
import json
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from yggdrasil_mcp.packs.ullr.browser import GhostBrowser

logger = logging.getLogger(__name__)

class YandexSOTA:
    """
    SOTA Yandex Reverse Image Search using GhostBrowser.
    Bypasses Tor blocks and extracts non-obvious visual links.
    """
    
    async def search(self, image_url: str) -> List[Dict[str, str]]:
        search_url = f"https://yandex.com/images/search?rpt=imageview&url={image_url}"
        
        async with GhostBrowser() as gb:
            # We wait for the 'cbir-section' which contains visually similar results
            html = await gb.scrape_full_content(search_url, wait_for=".cbir-section")
            if not html:
                return []
                
            soup = BeautifulSoup(html, "html.parser")
            results = []
            
            # Refined selectors for 2025 Yandex UI
            items = soup.select(".CbirSites-Item, .other-sites__item, .serp-item__link")
            for item in items:
                link = item.select_one("a.link") or (item if item.name == 'a' else None)
                title = item.select_one(".CbirSites-ItemTitle") or item.get("aria-label")
                
                if link and link.get("href"):
                    href = link.get("href")
                    if href.startswith("/"):
                        href = "https://yandex.com" + href
                        
                    results.append({
                        "title": title.get_text(strip=True) if hasattr(title, 'get_text') else "Visual Result",
                        "url": href
                    })
            
            return results[:15]

# Global instance
yandex_sota = YandexSOTA()
