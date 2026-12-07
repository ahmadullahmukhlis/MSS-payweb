import re
_SCOPE=re.compile(r"[A-Za-z0-9][A-Za-z0-9:._-]{0,79}")

class ScopePolicy:
    def __init__(self,allowed,*,defaults=()):
        self.allowed=self.parse(allowed)
        self.defaults=self.parse(defaults)
        if not self.defaults<=self.allowed: raise ValueError("Default scope not allowed")
    @staticmethod
    def parse(values):
        if isinstance(values,str): values=values.split()
        values=list(values)
        if len(values)>100 or any(not isinstance(v,str) or not _SCOPE.fullmatch(v) for v in values): raise ValueError("Invalid scope")
        return frozenset(values)
    def request(self,values=None):
        requested=self.defaults if values is None else self.parse(values)
        if not requested<=self.allowed: raise PermissionError("Scope not allowed")
        return requested
    def consent(self,requested,approved):
        requested=self.request(requested)
        approved=self.parse(approved)
        if not approved<=requested: raise PermissionError("Scope escalation")
        return " ".join(sorted(approved))
    def permits(self,granted,required):
        return self.parse(required)<=self.parse(granted)<=self.allowed
