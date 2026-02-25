import asyncio
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from yggdrasil_mcp.packs.loki.constants import IGNORE_PATTERNS, DEFAULT_SCAN_PATH

logger = logging.getLogger(__name__)

class SecurityScanner:
    """Base class for SAST tools."""
    async def _run_cmd(self, cmd: str, *args) -> Tuple[int, str, str]:
        try:
            process = await asyncio.create_subprocess_exec(
                cmd, *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            return process.returncode, stdout.decode('utf-8', errors='replace'), stderr.decode('utf-8', errors='replace')
        except Exception as e:
            return -1, "", str(e)

class BanditScanner(SecurityScanner):
    """Wraps the Bandit security linter for Python."""
    async def scan(self, path: str = DEFAULT_SCAN_PATH) -> Dict[str, Any]:
        logger.info(f"Running Bandit scan on {path}...")
        # -r: recursive, -f json: format, -lll: high severity only (optional)
        code, out, err = await self._run_cmd("bandit", "-r", path, "-f", "json", "-s", "B101") # Skip assert check for now
        
        try:
            return json.loads(out)
        except Exception:
            return {"error": "Failed to parse Bandit output", "raw": out or err}

class SemgrepScanner(SecurityScanner):
    """Wraps Semgrep for pattern-based static analysis."""
    async def scan(self, path: str = DEFAULT_SCAN_PATH) -> Dict[str, Any]:
        logger.info(f"Running Semgrep scan on {path}...")
        # --config auto: uses community rules, --json: format
        # Note: Semgrep config auto might try to hit the registry. 
        # For sovereign mode, we might want to specify local rules.
        code, out, err = await self._run_cmd("semgrep", "scan", "--config", "p/python", "--json", path)
        
        try:
            return json.loads(out)
        except Exception:
            return {"error": "Failed to parse Semgrep output", "raw": out or err}

class LokiSAST:
    """Orchestrates multiple SAST tools."""
    def __init__(self):
        self.bandit = BanditScanner()
        self.semgrep = SemgrepScanner()

    async def audit_codebase(self, path: str = DEFAULT_SCAN_PATH) -> Dict[str, Any]:
        results = await asyncio.gather(
            self.bandit.scan(path),
            self.semgrep.scan(path)
        )
        
        return {
            "bandit": results[0],
            "semgrep": results[1],
            "summary": self._generate_summary(results[0], results[1])
        }

    def _generate_summary(self, bandit: Dict, semgrep: Dict) -> Dict:
        b_issues = len(bandit.get("results", [])) if "results" in bandit else 0
        s_issues = len(semgrep.get("results", [])) if "results" in semgrep else 0
        
        total = b_issues + s_issues
        status = "SECURE" if total == 0 else "VULNERABLE" if total > 5 else "WARNING"
        
        return {
            "total_issues": total,
            "status": status,
            "bandit_count": b_issues,
            "semgrep_count": s_issues
        }

# Global instance
loki_sast = LokiSAST()