import pytest
import asyncio
from yggdrasil_mcp.core.bus import bus, Event
from yggdrasil_mcp.storage.audit import audit_logger
from yggdrasil_mcp.core.context import YggContext, Domain
from yggdrasil_mcp.core.policy.models import Action, Resource, ResourceType, Decision

@pytest.mark.asyncio
async def test_event_bus():
    received = []
    async def handler(event: Event):
        received.append(event)
    
    bus.subscribe("test_event", handler)
    
    evt = Event(id="1", type="test_event", source="test", payload={"msg": "hello"})
    await bus.publish(evt)
    
    assert len(received) == 1
    assert received[0].payload["msg"] == "hello"

def test_audit_logger(tmp_path):
    # Use tmp_path for DB
    db_path = tmp_path / "test_audit.db"
    logger = audit_logger.__class__(db_path)
    
    ctx = YggContext(active_domain=Domain.MUNINN, user_id="u1")
    res = Resource(type=ResourceType.MEMORY, domain=Domain.MUNINN, identifier="m1")
    
    logger.log_policy_decision(ctx, Action.READ, res, Decision.ALLOW, "Testing", 0.0)
    
    # Verify insert
    rows = list(logger.db["access_log"].rows)
    assert len(rows) == 1
    assert rows[0]["user_id"] == "u1"
    assert rows[0]["decision"] == "allow"