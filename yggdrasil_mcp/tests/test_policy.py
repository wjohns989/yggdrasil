import pytest
from yggdrasil_mcp.core.context import YggContext, Domain, Scope
from yggdrasil_mcp.core.policy.models import Resource, ResourceType, Action, Decision
from yggdrasil_mcp.core.policy.engine import PolicyEngine

@pytest.fixture
def engine():
    return PolicyEngine()

def test_same_domain_access_allowed(engine):
    """Test that accessing a resource in the same domain is allowed."""
    ctx = YggContext(active_domain=Domain.MUNINN, user_id="test_user")
    res = Resource(type=ResourceType.MEMORY, domain=Domain.MUNINN, identifier="mem_1")
    
    result = engine.enforce(ctx, Action.READ, res)
    assert result.decision == Decision.ALLOW

def test_cross_domain_access_denied(engine):
    """Test that accessing a resource in a different domain is denied by default."""
    ctx = YggContext(active_domain=Domain.MUNINN, user_id="test_user")
    res = Resource(type=ResourceType.MEMORY, domain=Domain.KVASIR, identifier="lore_1")
    
    result = engine.enforce(ctx, Action.READ, res)
    assert result.decision == Decision.DENY
    assert "Domain Isolation" in result.reason

def test_system_domain_access_allowed(engine):
    """System domain should ideally be able to access everything (or specific logic)."""
    ctx = YggContext(active_domain=Domain.SYSTEM, user_id="admin")
    res = Resource(type=ResourceType.MEMORY, domain=Domain.MUNINN, identifier="mem_1")
    
    result = engine.enforce(ctx, Action.READ, res)
    # Depending on design, System might be omnipotent or strict. 
    # For now, let's assume System is omnipotent for management.
    assert result.decision == Decision.ALLOW

def test_bridge_token_access_allowed(engine):
    """Test that cross-domain access is allowed with a valid bridge token."""
    # This assumes we implement bridge token logic. 
    # For this test, we'll assume the engine checks `ctx.bridge_token`.
    ctx = YggContext(
        active_domain=Domain.MUNINN, 
        user_id="test_user", 
        bridge_token="valid_token"
    )
    res = Resource(type=ResourceType.MEMORY, domain=Domain.KVASIR, identifier="lore_1")
    
    # We might need to mock the token validation, but for V1 engine, 
    # we can just check if *any* token is present or a specific one.
    # Let's assume the simple logic: if bridge_token is set, it allows ONE cross-over.
    # OR more strictly: the token must match the target domain.
    # Let's keep it simple: "bridge_all" allows it.
    
    # NOTE: In a real impl, this would be cryptographically verified.
    # Here we simulate the logic.
    ctx = ctx.model_copy(update={"bridge_token": "permit_kvasir"})
    
    result = engine.enforce(ctx, Action.BRIDGE, res)
    assert result.decision == Decision.ALLOW
