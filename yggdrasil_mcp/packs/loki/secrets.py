import re
import os
import math
from typing import List, Dict, Any
from pathlib import Path
from yggdrasil_mcp.packs.loki.constants import SECRET_REGEXES, IGNORE_PATTERNS, DEFAULT_SCAN_PATH

class SecretHunter:
    """
    Recursive filesystem scanner for secrets and high-entropy strings.
    """
    
    def __init__(self, root_path: str = DEFAULT_SCAN_PATH):
        self.root = Path(root_path)
        self.patterns = {name: re.compile(regex) for name, regex in SECRET_REGEXES.items()}

    def scan(self) -> List[Dict[str, Any]]:
        findings = []
        for path in self.root.rglob("*"):
            if self._should_ignore(path):
                continue
            
            if path.is_file():
                file_findings = self._scan_file(path)
                findings.extend(file_findings)
                
        return findings

    def _should_ignore(self, path: Path) -> bool:
        parts = path.parts
        return any(p in IGNORE_PATTERNS for p in parts) or any(p.startswith(".") for p in parts if p != ".")

    def _scan_file(self, path: Path) -> List[Dict[str, Any]]:
        findings = []
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                
                # Regex Check
                for name, pattern in self.patterns.items():
                    matches = pattern.finditer(content)
                    for match in matches:
                        findings.append({
                            "type": name,
                            "file": str(path),
                            "snippet": match.group()[:10] + "..." + match.group()[-5:],
                            "severity": "CRITICAL"
                        })
                
                # Entropy Check (Simple implementation for high-entropy strings)
                # ... would go here ...
        except Exception:
            pass
        return findings

# Global instance
secret_hunter = SecretHunter()
