import re
import logging

logger = logging.getLogger(__name__)

# Basic patterns for secret detection
SECRET_PATTERNS = [
    # Generic API Keys (e.g., sk-..., AIza...)
    (re.compile(r"(?i)(api[_-]?key|secret|token)[\s:=]+['\"]?([a-zA-Z0-9\-_]{20,})['\"]?"), r'\1=[REDACTED]'),
    (re.compile(r'sk-[a-zA-Z0-9]{40,}'), '[REDACTED:OPENAI_KEY]'),
    (re.compile(r'AIza[0-9A-Za-z-_]{35}'), '[REDACTED:GCP_KEY]'),
    # Bearer tokens
    (re.compile(r'(?i)bearer\s+[a-zA-Z0-9\-\._~\+/]+=*'), 'Bearer [REDACTED:TOKEN]'),
]

class RedactionEngine:
    """
    Scrubs sensitive information from text before it leaves the Yggdrasil boundary.
    """
    def __init__(self, strict_mode: bool = True):
        self.strict_mode = strict_mode

    def redact(self, text: str) -> str:
        if not text:
            return text
            
        redacted_text = text
        for pattern, replacement in SECRET_PATTERNS:
            redacted_text = pattern.sub(replacement, redacted_text)
            
        if redacted_text != text:
            logger.debug("Redaction Engine modified text to prevent secret leakage.")
            
        return redacted_text

# Singleton
redaction_engine = RedactionEngine()