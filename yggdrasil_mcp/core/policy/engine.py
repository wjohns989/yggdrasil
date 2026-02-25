from yggdrasil_mcp.core.context import YggContext, Domain
from yggdrasil_mcp.core.policy.models import Resource, Action, PolicyResult, Decision

class PolicyEngine:
    """
    Central Policy Decision Point (PDP).
    Enforces Domain Isolation and Scoping rules.
    """
    
    def enforce(self, ctx: YggContext, action: Action, resource: Resource) -> PolicyResult:
        # 1. System Domain Override (God Mode)
        if ctx.active_domain == Domain.SYSTEM:
            return PolicyResult(
                decision=Decision.ALLOW,
                reason="System Domain Access",
                risk_score=0.0
            )

        # 2. Same Domain Access
        if ctx.active_domain == resource.domain:
            return PolicyResult(
                decision=Decision.ALLOW,
                reason=f"Same Domain ({ctx.active_domain.value}) Access",
                risk_score=0.1
            )

        # 3. Cross-Domain Bridging
        # Logic: If a bridge token is present, we check if it grants access.
        # For V1, we assume any non-empty bridge token grants access for 'BRIDGE' action
        # or if explicit 'Action.BRIDGE' is requested.
        
        # Scenario: Trying to READ Kvasir from Muninn
        if ctx.bridge_token:
            # TODO: Verify token signature and scope (e.g., token only allows Muninn->Kvasir)
            # For now, simplistic check:
            return PolicyResult(
                decision=Decision.ALLOW,
                reason=f"Bridge Token Authorized: {ctx.bridge_token}",
                risk_score=0.5 # Bridging is inherently riskier
            )

        # 4. Default Deny
        return PolicyResult(
            decision=Decision.DENY,
            reason=f"Domain Isolation: {ctx.active_domain.value} cannot access {resource.domain.value}",
            risk_score=1.0
        )
