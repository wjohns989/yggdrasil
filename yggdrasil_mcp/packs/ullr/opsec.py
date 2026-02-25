import random
from typing import Optional, Dict
from pydantic import BaseModel, Field

# List of modern browser User-Agents
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:132.0) Gecko/20100101 Firefox/132.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:132.0) Gecko/20100101 Firefox/132.0",
    "Mozilla/5.0 (iPhone; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
]

class OpSecConfig(BaseModel):
    """Configuration for Ullr OpSec layer."""
    use_proxy: bool = Field(default=False)
    proxy_url: Optional[str] = Field(default="socks5://127.0.0.1:9050") # Default Tor
    rotate_ua: bool = Field(default=True)

class OpSecManager:
    """
    Manages anonymity and fingerprinting resistance for outgoing requests.
    """
    def __init__(self, config: Optional[OpSecConfig] = None):
        self.config = config or OpSecConfig()

    def get_headers(self) -> Dict[str, str]:
        """Generate human-like headers."""
        ua = random.choice(USER_AGENTS) if self.config.rotate_ua else USER_AGENTS[0]
        return {
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
        }

    def get_proxy(self) -> Optional[str]:
        """Return proxy string if enabled."""
        return self.config.proxy_url if self.config.use_proxy else None

# Singleton-ready instance
opsec = OpSecManager()
