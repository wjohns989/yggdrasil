import logging
import json
import httpx
from typing import List, Dict, Any
from yggdrasil_mcp.packs.ullr.browser import GhostBrowser
from yggdrasil_mcp.core.config import config

logger = logging.getLogger(__name__)

# Basic payloads for discrete probing
SQLI_PAYLOADS = ["'", "''", "\"", "OR 1=1--", "SLEEP(5)--"]
XSS_PAYLOADS = ["<script>alert(1)</script>", "<img src=x onerror=alert(1)>", "';alert(1)//"]

class VulnerabilityAnalyzer:
    """
    Discrete vulnerability analysis for web and infrastructure.
    """
    
    async def probe_web_sqli(self, url: str, param: str) -> Dict[str, Any]:
        """
        Discrete SQLi check via GhostBrowser to evade TAF/WAF.
        """
        async with GhostBrowser() as gb:
            page = await gb.new_stealth_page()
            results = {"vulnerable": False, "findings": []}
            
            for p in SQLI_PAYLOADS:
                target = f"{url}?{param}={p}"
                try:
                    await page.goto(target, wait_until="networkidle")
                    content = await page.content()
                    
                    # Error-based detection
                    errors = ["SQL syntax", "mysql_fetch_array", "ORA-00900", "Unclosed quotation mark"]
                    if any(err in content for err in errors):
                        results["vulnerable"] = True
                        results["findings"].append(f"SQL Error detected with payload: {p}")
                except Exception:
                    continue
            return results

    async def match_banner_to_cve(self, banner: str) -> List[Dict[str, Any]]:
        """
        Correlate a service banner with known CVEs using a local/on-demand index.
        Note: Requires a CVE dataset or sovereign scraping of NVD.
        """
        # For Phase 3, we use an LLM-assisted matcher to simulate a local knowledge base
        prompt = (
            f"Analyze the following service banner and identify 3 potential high-impact CVEs "
            f"(Common Vulnerabilities and Exposures) associated with it. Banner: '{banner}'. "
            f"Return JSON only: [{{'cve_id': '...', 'description': '...'}}]"
        )
        
        from yggdrasil_mcp.providers.llm import llm_service
        try:
            resp = await llm_service.generate(prompt)
            # Find JSON
            if "```json" in resp:
                resp = resp.split("```json")[1].split("```")[0]
            return json.loads(resp.strip())
        except Exception:
            return []

# Global instance
vuln_analyzer = VulnerabilityAnalyzer()
