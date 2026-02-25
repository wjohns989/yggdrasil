import httpx
import logging
from typing import List, Dict, Any, Optional
from yggdrasil_mcp.packs.ullr.opsec import opsec

logger = logging.getLogger(__name__)

class BreachAnalyzer:
    """
    Search for leaked data and credentials in public repositories.
    """
    
    async def check_leak(self, identifier: str) -> List[Dict[str, Any]]:
        """
        Check if an email or username exists in known breaches.
        Uses unauthenticated scrapers/APIs (e.g. leakcheck.net public tier).
        """
        headers = opsec.get_headers()
        proxy = opsec.get_proxy()
        
        # Public lookup (limited but unauthenticated)
        # Note: In a production environment, you might use local breach database parses.
        url = f"https://leakcheck.net/api/public?check={identifier}"
        
        try:
            async with httpx.AsyncClient(headers=headers, proxy=proxy, timeout=10.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("success") and data.get("found") > 0:
                        return data.get("sources", [])
        except Exception as e:
            logger.warning(f"Breach check failed for {identifier}: {e}")
            
        return []

    def parse_local_leak(self, file_path: str, pattern: str) -> List[str]:
        """
        Grep through a local breach dump file for a pattern (email/user).
        """
        matches = []
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if pattern in line:
                        matches.append(line.strip())
        except Exception as e:
            logger.error(f"Local leak parse failed: {e}")
        return matches

# Global instance
breach_analyzer = BreachAnalyzer()
