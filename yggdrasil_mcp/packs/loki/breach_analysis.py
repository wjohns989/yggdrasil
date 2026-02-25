import os
import mmap
import logging
from typing import List, Dict, Any, Optional
import re

logger = logging.getLogger(__name__)

class LocalLeakParser:
    """
    Sovereign analysis of raw data breach dumps.
    No external APIs, handles gigabyte-scale text files locally.
    """
    
    def search_local_dumps(self, pattern: str, dump_dir: str) -> List[Dict[str, str]]:
        """
        Grep through a directory of raw breach dumps efficiently using mmap.
        """
        findings = []
        if not os.path.exists(dump_dir):
            return []

        for filename in os.listdir(dump_dir):
            file_path = os.path.join(dump_dir, filename)
            if os.path.isfile(file_path):
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        # Use memory mapping for large file performance
                        size = os.path.getsize(file_path)
                        if size == 0: continue
                        
                        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
                            # Simple regex search in mmap
                            matches = re.finditer(pattern.encode(), mm)
                            for m in matches:
                                start = max(0, m.start() - 50)
                                end = min(mm.size(), m.end() + 50)
                                snippet = mm[start:end].decode('utf-8', errors='ignore')
                                findings.append({
                                    "file": filename,
                                    "snippet": snippet.strip()
                                })
                except Exception as e:
                    logger.warning(f"Failed to parse {filename}: {e}")
                    
        return findings[:20]

    async def analyze_credential_health(self, username: str, results: List[Dict[str, str]]) -> str:
        """
        Uses local LLM to analyze the risk of found leaked credentials.
        """
        from yggdrasil_mcp.providers.llm import llm_service
        prompt = f"""
        Analyze these raw breach snippets for user '{username}'.
        Identify if any cleartext passwords, hashes, or PII (address, phone) are visible.
        Assess the credential reuse risk.
        
        Snippets: {json.dumps(results)}
        
        Return a 'Credential Risk Assessment' report.
        """
        return await llm_service.generate(prompt)

# Global instance
leak_parser = LocalLeakParser()
