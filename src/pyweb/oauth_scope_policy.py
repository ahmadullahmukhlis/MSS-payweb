import re
from itertools import islice
_SCOPE=re.compile(r"[A-Za-z0-9][A-Za-z0-9:._-]{0,79}")
class ScopePolicy:
    def __init__(self,allowed,*,defaults=()):
        self.allowed=self.parse(allowed)
        self.defaults=self.parse(defaults)
        if not self.defaults<=self.allowed: raise ValueError("Default scope not allowed")
    @staticmethod
    def parse(values):
        if isinstance(values,str):
            if len(values)>8100 or any(c.isspace() and c!=" " for c in values): raise ValueError("Invalid scope text")
            values=values.split()
        if values is None or isinstance(values,(bytes,dict)): raise ValueError("Invalid scope inventory")
        values=list(islice(values,101))
        if len(values)>100 or any(not isinstance(v,str) or not _SCOPE.fullmatch(v) for v in values): raise ValueError("Invalid scope")
        return frozenset(values)
    def request(self,values=None):
        requested=self.defaults if values is None else self.parse(values)
        if not requested<=self.allowed: raise PermissionError("Scope not allowed")
        return requested
    def consent(self,requested,approved,*,required=()):
        requested=self.request(requested)
        approved=self.parse(approved)
        if not approved<=requested: raise PermissionError("Scope escalation")
        mandatory=self.parse(required)
        if not mandatory<=approved:raise PermissionError('Required scope declined')
        return " ".join(sorted(approved))
    def permits(self,granted,required):
        return self.parse(required)<=self.parse(granted)<=self.allowed

    def allowed_scopes(self):
        return tuple(sorted(self.allowed))

    def default_scopes(self):
        return tuple(sorted(self.defaults))

    def denied_scopes(self,values):
        return tuple(sorted(self.parse(values)-self.allowed))

    def missing_scopes(self,granted,required):
        granted=self.request(granted);required=self.request(required)
        return tuple(sorted(required-granted))

    def restrict(self,allowed):
        allowed=self.request(allowed)
        return ScopePolicy(allowed,defaults=self.defaults & allowed)

    def scope_string(self,values=None):
        return " ".join(sorted(self.request(values)))

    def consent_report(self,requested,approved):
        request=self.request(requested)
        granted=self.parse(self.consent(request,approved))
        return {"requested":tuple(sorted(request)),"granted":tuple(sorted(granted)),"declined":tuple(sorted(request-granted))}

    def require_scopes(self,granted,required):
        if not self.permits(granted,required):raise PermissionError("Insufficient scope")
        return True

    def narrow_grant(self,granted,desired):
        return self.consent(self.request(granted),desired)

    def scope_change(self,previous,current):
        previous=self.request(previous);current=self.request(current)
        return {"added":tuple(sorted(current-previous)),"removed":tuple(sorted(previous-current)),"retained":tuple(sorted(previous & current))}
