import functools
from typing import Callable, Any
from mcp.server.fastmcp import FastMCP
from yggdrasil_mcp.core.context import get_context, Domain, set_context
from yggdrasil_mcp.core.policy.engine import PolicyEngine
from yggdrasil_mcp.core.policy.models import Action, Resource, ResourceType, Decision
from yggdrasil_mcp.storage.audit import audit_logger
import logging

logger = logging.getLogger(__name__)
policy_engine = PolicyEngine()

def ygg_tool(mcp: FastMCP, name: str, domain: Domain, action: Action, resource_type: ResourceType, description: str = None):
    """
    Decorator for registering Yggdrasil MCP tools.
    Automatically enforces policy and logs the audit trail before execution.
    """
    def decorator(func: Callable):
        @mcp.tool(name=name, description=description or func.__doc__)
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            ctx = get_context()
            
            # Define the abstract resource being accessed
            resource = Resource(
                type=resource_type,
                domain=domain,
                identifier=name # The tool name acts as the resource identifier for execution
            )
            
            # Enforce Policy (Checks if the caller's context allows accessing this resource)
            policy_result = policy_engine.enforce(ctx, action, resource)
            
            # Audit Log
            audit_logger.log_policy_decision(
                ctx=ctx,
                action=action,
                resource=resource,
                decision=policy_result.decision,
                reason=policy_result.reason,
                risk_score=policy_result.risk_score
            )
            
            if policy_result.decision == Decision.DENY:
                raise PermissionError(f"Access Denied: {policy_result.reason}")
            
            # Now, we elevate privileges to the tool's domain for internal operations
            # if we successfully passed the policy check (e.g. via Bridge Token or same domain).
            # YggContext is frozen, so we create a new instance with the elevated domain.
            elevated_ctx = ctx.model_copy(update={"active_domain": domain})
            set_context(elevated_ctx)
            
            try:
                # Execute the actual tool logic
                result = await func(*args, **kwargs)
                return result
            finally:
                # Revert context to original
                set_context(ctx)
                
        return wrapper
    return decorator