from typing import List

# Default ignore patterns for scanners
IGNORE_PATTERNS: List[str] = [
    ".venv",
    "__pycache__",
    ".git",
    "tests",
    "docs",
    ".loki",
    "node_modules",
]

# High-entropy secret patterns
SECRET_REGEXES = {
    "OpenAI API Key": r"sk-[a-zA-Z0-9]{48}",
    "Google API Key": r"AIza[0-9A-Za-z\-_]{35}",
    "AWS Access Key": r"AKIA[0-9A-Z]{16}",
    "Slack Token": r"xox[baprs]-[0-9a-zA-Z]{10,48}",
    "GitHub Token": r"gh[pous]_[a-zA-Z0-9]{36,255}",
    "Generic Private Key": r"-----BEGIN [A-Z ]+ PRIVATE KEY-----",
}

# Severity definitions
SEVERITY_LEVELS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]

# Default scan targets
DEFAULT_SCAN_PATH = "."
