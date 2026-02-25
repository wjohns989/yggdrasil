import asyncio
import httpx
import dns.resolver
from typing import List, Dict, Any
from yggdrasil_mcp.packs.ullr.opsec import opsec
import logging

logger = logging.getLogger(__name__)

# Prioritized OSINT platforms for username lookup
SOCIAL_PLATFORMS = {
    "GitHub": "https://github.com/{}",
    "Reddit": "https://www.reddit.com/user/{}",
    "Twitter": "https://twitter.com/{}",
    "Instagram": "https://www.instagram.com/{}/",
    "LinkedIn": "https://www.linkedin.com/in/{}",
    "Pinterest": "https://www.pinterest.com/{}/",
    "TikTok": "https://www.tiktok.com/@{}",
    "Twitch": "https://www.twitch.tv/{}",
    "Steam": "https://steamcommunity.com/id/{}",
    "Medium": "https://medium.com/@{}",
}

class OSINTProvider:
    """
    Native OSINT tools for identity and infrastructure reconnaissance.
    """
    
    async def find_user(self, username: str) -> List[Dict[str, str]]:
        """
        Check for existence of a username across major platforms.
        """
        results = []
        headers = opsec.get_headers()
        proxy = opsec.get_proxy()
        
        async with httpx.AsyncClient(headers=headers, proxy=proxy, timeout=5.0, follow_redirects=True) as client:
            tasks = []
            for platform, url_tpl in SOCIAL_PLATFORMS.items():
                url = url_tpl.format(username)
                tasks.append(self._check_platform(client, platform, url))
            
            platform_results = await asyncio.gather(*tasks)
            results = [r for r in platform_results if r["found"]]
            
        return results

    async def _check_platform(self, client: httpx.AsyncClient, name: str, url: str) -> Dict[str, Any]:
        try:
            resp = await client.get(url)
            # Simplistic presence check: 200 OK and no "not found" style text in body
            if resp.status_code == 200:
                body = resp.text.lower()
                # Most platforms return 404, but some return 200 with "User not found"
                not_found_markers = ["not found", "doesn't exist", "can't find"]
                if not any(marker in body for marker in not_found_markers):
                    return {"platform": name, "url": url, "found": True}
        except Exception as e:
            logger.debug(f"OSINT check failed for {name}: {e}")
        return {"platform": name, "url": url, "found": False}

    def recon_domain(self, domain: str) -> Dict[str, Any]:
        """
        Gather DNS intelligence for a domain.
        """
        info = {"domain": domain, "records": {}}
        record_types = ["A", "MX", "TXT", "NS", "SOA"]
        
        for rt in record_types:
            try:
                answers = dns.resolver.resolve(domain, rt)
                info["records"][rt] = [str(rdata) for r in answers for rdata in (r.strings if rt == "TXT" else [r])]
            except Exception:
                continue
                
        return info

# Global instance
osint_provider = OSINTProvider()
