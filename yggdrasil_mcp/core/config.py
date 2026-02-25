from enum import Enum
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

class YggdrasilConfig(BaseSettings):
    """
    Global configuration for the Yggdrasil MCP Suite.
    Loads from environment variables (YGG_*) and optionally a .env file.
    """
    
    # Environment
    env: str = Field(default="development", description="Environment: development, production, testing")
    log_level: LogLevel = Field(default=LogLevel.INFO, description="Logging level")
    
    # Storage Paths
    data_dir: Path = Field(default=Path("~/.yggdrasil").expanduser(), description="Root directory for Yggdrasil data")
    audit_db_name: str = Field(default="yggdrasil_audit.db", description="Filename for the audit SQLite database")
    
    # Vector Store
    vector_store_path: Optional[Path] = Field(default=None, description="Path to local vector store (if None, uses data_dir/vectors)")
    
    # Local AI
    ollama_url: str = Field(default="http://localhost:11434", description="URL for Ollama instance")
    lm_studio_url: str = Field(default="http://localhost:1234/v1", description="URL for LM Studio OpenAI-compatible endpoint")
    
    tavily_api_key: Optional[str] = Field(default=None, description="API Key for Tavily Search")
    
    # Feature Flags
    enabled_packs: List[str] = Field(
        default=["muninn", "mimir"], 
        description="List of enabled capability packs"
    )
    
    model_config = SettingsConfigDict(
        env_prefix="YGG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def audit_db_path(self) -> Path:
        return self.data_dir / self.audit_db_name

    @property
    def vector_db_path(self) -> Path:
        return self.vector_store_path or (self.data_dir / "vectors")

    def ensure_dirs(self):
        """Create necessary directories if they don't exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.vector_store_path:
            self.vector_db_path.mkdir(parents=True, exist_ok=True)

# Global singleton for easy access (lazy load recommended in real app, but this is simple)
config = YggdrasilConfig()