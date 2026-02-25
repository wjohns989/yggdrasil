from openai import AsyncOpenAI
from yggdrasil_mcp.core.config import config
from yggdrasil_mcp.providers.health import health_provider
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class LLMService:
    """
    Unified client for local inference.
    Prioritizes LM Studio, falls back to Ollama if needed.
    """
    def __init__(self):
        # Default to LM Studio OpenAI-compatible endpoint
        self.client = AsyncOpenAI(
            base_url=config.lm_studio_url,
            api_key="not-needed-for-local"
        )

    async def generate(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        """
        Generate a completion using the local LLM.
        Auto-detects active provider.
        """
        # Simple routing: check health of LM Studio first
        lm_health = await health_provider.check_lm_studio()
        
        if lm_health["status"] == "offline":
            logger.info("LM Studio offline, attempting Ollama routing...")
            self.client.base_url = f"{config.ollama_url}/v1" # Ollama also has OpenAI compat
        
        # Determine model
        # If no model provided, try to find the first one loaded in the provider
        target_model = model
        if not target_model:
            health = await health_provider.get_all_health()
            if health["lm_studio"]["status"] == "online" and health["lm_studio"]["models"]:
                target_model = health["lm_studio"]["models"][0]["id"]
            elif health["ollama"]["status"] == "online" and health["ollama"]["models"]:
                target_model = health["ollama"]["models"][0]["name"]
            else:
                target_model = "local-model" # Fallback string

        try:
            response = await self.client.chat.completions.create(
                model=target_model,
                messages=[{"role": "user", "content": prompt}],
                **kwargs
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"LLM Generation failed: {e}")
            raise

llm_service = LLMService()
