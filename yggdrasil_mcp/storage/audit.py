from pathlib import Path
from sqlite_utils import Database
from yggdrasil_mcp.core.config import config
from yggdrasil_mcp.core.context import YggContext
from yggdrasil_mcp.core.policy.models import Action, Resource, Decision
from datetime import datetime, timezone

class AuditLogger:
    """
    Logs all access decisions and operations to SQLite.
    """
    def __init__(self, db_path: Path = None):
        self._db_path = db_path
        self._db_instance = None

    @property
    def db(self) -> Database:
        if self._db_instance is None:
            path = self._db_path or config.audit_db_path
            # Ensure directory exists
            path.parent.mkdir(parents=True, exist_ok=True)
            self._db_instance = Database(path)
            self._ensure_schema()
        return self._db_instance

    def _ensure_schema(self):
        # Access Log
        self.db["access_log"].create({
            "trace_id": str,
            "user_id": str,
            "timestamp": float,
            "domain": str,
            "action": str,
            "resource_type": str,
            "resource_id": str,
            "decision": str,
            "reason": str,
            "risk_score": float
        }, pk="id", if_not_exists=True)

    def log_policy_decision(self, ctx: YggContext, action: Action, resource: Resource, decision: Decision, reason: str, risk_score: float):
        self.db["access_log"].insert({
            "trace_id": str(ctx.trace_id),
            "user_id": ctx.user_id,
            "timestamp": datetime.now(timezone.utc).timestamp(),
            "domain": ctx.active_domain.value,
            "action": action.value,
            "resource_type": resource.type.value,
            "resource_id": resource.identifier,
            "decision": decision.value,
            "reason": reason,
            "risk_score": risk_score
        })

# Singleton
audit_logger = AuditLogger()