import httpx
from typing import Dict, Any
from yggdrasil_mcp.core.config import config
import logging

logger = logging.getLogger(__name__)

class HealthProvider:
    """
    Checks status of external local AI providers (Ollama, LM Studio).
    """
    
    async def check_ollama(self) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{config.ollama_url}/api/tags")
                if resp.status_code == 200:
                    return {"status": "online", "models": resp.json().get("models", [])}
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
        return {"status": "offline", "error": "Connection failed"}

    async def check_lm_studio(self) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                # LM Studio v1 OpenAI compat endpoint
                resp = await client.get(f"{config.lm_studio_url}/models")
                if resp.status_code == 200:
                    return {"status": "online", "models": resp.json().get("data", [])}
        except Exception as e:
            logger.warning(f"LM Studio health check failed: {e}")
        return {"status": "offline", "error": "Connection failed"}

    async def get_all_health(self) -> Dict[str, Any]:
        return {
            "ollama": await self.check_ollama(),
            "lm_studio": await self.check_lm_studio()
        }

health_provider = HealthProvider()
