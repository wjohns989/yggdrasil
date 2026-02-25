from enum import Enum
from typing import Optional, Any, Dict
from pydantic import BaseModel, Field
from yggdrasil_mcp.core.context import Domain, Scope

class Action(str, Enum):
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    BRIDGE = "bridge" # Special action for moving data between domains

class ResourceType(str, Enum):
    MEMORY = "memory"
    TOOL = "tool"
    FILE = "file"
    NETWORK = "network"

class Resource(BaseModel):
    """
    Represents a resource being accessed.
    """
    type: ResourceType
    domain: Domain = Field(description="The domain this resource belongs to")
    identifier: str = Field(description="Unique identifier (e.g., file path, memory ID)")
    metadata: Dict[str, Any] = Field(default_factory=dict)

class Decision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"

class PolicyResult(BaseModel):
    decision: Decision
    reason: str
    risk_score: float = Field(default=0.0, ge=0.0, le=1.0)
    required_redaction: bool = False
