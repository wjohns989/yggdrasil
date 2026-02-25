from contextvars import ContextVar
from typing import Optional
from uuid import uuid4, UUID
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum

class Scope(str, Enum):
    GLOBAL = "global"
    PROJECT = "project"
    SESSION = "session"

class Domain(str, Enum):
    SYSTEM = "system"
    MUNINN = "muninn"   # Coding
    KVASIR = "kvasir"   # Narrative
    ULLR = "ullr"       # Research
    LOKI = "loki"       # Security
    MIMIR = "mimir"     # Routing
    INTEROP = "interop" # Relay

class YggContext(BaseModel):
    """
    Request-scoped context for Yggdrasil operations.
    Carries identity, trace info, and active isolation scopes.
    """
    trace_id: UUID = Field(default_factory=uuid4, description="Unique ID for this operation chain")
    user_id: str = Field(default="global_user", description="Identity of the caller")
    
    # Isolation
    active_scope: Scope = Field(default=Scope.GLOBAL, description="Current operational scope")
    active_domain: Domain = Field(default=Domain.SYSTEM, description="Current active capability domain")
    project_id: Optional[str] = Field(default=None, description="Project identifier if scope is PROJECT")
    
    # Security
    bridge_token: Optional[str] = Field(default=None, description="Token authorizing cross-domain access")

    model_config = ConfigDict(frozen=True)

# Context Variable for async propagation
_request_context: ContextVar[YggContext] = ContextVar("ygg_request_context", default=YggContext())

def get_context() -> YggContext:
    """Retrieve the current execution context."""
    return _request_context.get()

def set_context(ctx: YggContext):
    """Set the current execution context (use in middleware/entry points)."""
    _request_context.set(ctx)