"""Calculate a narrower scope set; does not issue tokens or extend expiry."""
from .oauth_scope_policy import ScopePolicy
def delegate_scopes(policy,granted,requested,*,ceiling,required=()):
    if not isinstance(policy,ScopePolicy) or granted is None or requested is None or ceiling is None:
        raise ValueError("Explicit scope sets required")
    parent=policy.request(granted)
    child=policy.request(requested)
    limit=policy.request(ceiling)
    mandatory=policy.request(required)
    if not child or not mandatory<=child or not child<=parent or not child<=limit:
        raise PermissionError("Delegated scope denied")
    return " ".join(sorted(child))
