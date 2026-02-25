import logging
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from yggdrasil_mcp.packs.ullr.browser import GhostBrowser

logger = logging.getLogger(__name__)

class SocialSOTA:
    """
    JS-aware social media investigation using GhostBrowser.
    Bypasses simple blockers on Instagram, X, LinkedIn.
    """
    
    async def profile_recon(self, platform: str, username: str) -> Dict[str, Any]:
        """
        Extract profile metadata from a public social page.
        """
        urls = {
            "instagram": f"https://www.instagram.com/{username}/",
            "twitter": f"https://x.com/{username}",
            "github": f"https://github.com/{username}",
        }
        
        if platform.lower() not in urls:
            return {"error": "Unsupported platform"}
            
        url = urls[platform.lower()]
        async with GhostBrowser() as gb:
            html = await gb.scrape_full_content(url)
            if not html:
                return {"status": "blocked_or_empty"}
                
            soup = BeautifulSoup(html, "html.parser")
            
            # General metadata extraction
            meta_desc = soup.find("meta", attrs={"name": "description"})
            og_title = soup.find("meta", attrs={"property": "og:title"})
            
            return {
                "platform": platform,
                "username": username,
                "bio": meta_desc.get("content") if meta_desc else "N/A",
                "display_name": og_title.get("content") if og_title else username,
                "is_public": True if html else False
            }

# Global instance
social_sota = SocialSOTA()
