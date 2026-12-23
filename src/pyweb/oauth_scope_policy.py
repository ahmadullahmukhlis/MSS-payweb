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

    def with_defaults(self,defaults):
        return ScopePolicy(self.allowed,defaults=defaults)

    def intersect(self,other):
        if not isinstance(other,ScopePolicy): raise TypeError("Expected scope policy")
        return ScopePolicy(self.allowed & other.allowed,defaults=self.defaults & other.defaults)

    def revoke(self,granted,removed):
        grant=self.request(granted)
        removed=self.request(removed)
        return " ".join(sorted(grant-removed))

    def delegate(self,granted,requested):
        grant=self.request(granted)
        return self.consent(grant,requested)

    def permits_any(self,granted,required):
        granted=self.parse(granted)
        required=self.parse(required)
        return granted<=self.allowed and required<=self.allowed and bool(granted & required)

    def require_any(self,granted,required):
        if not self.permits_any(granted,required): raise PermissionError("Insufficient scope")
        return True

    def grant_report(self,granted,required):
        granted=self.request(granted)
        required=self.request(required)
        return {"granted":tuple(sorted(granted)),"missing":tuple(sorted(required-granted)),"permitted":required<=granted}

    def scope_dependency(self,resolve,required):
        from fastapi import Request,HTTPException
        from .orm_tools import sync_call
        required=self.request(required)
        if not callable(resolve): raise TypeError("Expected scope resolver")
        def dependency(request:Request):
            granted=sync_call(resolve,request)
            if granted is None: raise HTTPException(401,"Authentication required",headers={"WWW-Authenticate":"Bearer","Cache-Control":"no-store"})
            try: self.require_scopes(granted,required)
            except (ValueError,PermissionError,TypeError): raise HTTPException(403,"Insufficient scope",headers={"Cache-Control":"no-store"}) from None
            return self.request(granted)
        return dependency

    def grant_guard(self,required,handler):
        from .orm_tools import sync_call
        required=self.request(required)
        if not callable(handler): raise TypeError("Expected handler")
        def invoke(granted,*args,**kwargs):
            self.require_scopes(granted,required)
            return sync_call(handler,*args,**kwargs)
        return invoke

    def scope_catalog(self):
        return tuple({"scope":s,"default":s in self.defaults} for s in self.allowed_scopes())

    def is_allowed(self,scope):
        return self.parse([scope])<=self.allowed

    def optional_scopes(self):
        return tuple(sorted(self.allowed-self.defaults))

    def without_scopes(self,scopes):
        removed=self.request(scopes)
        return self.restrict(self.allowed-removed)

    def consent_required_report(self,requested,approved,required):
        requested=self.request(requested); approved=self.request(approved); required=self.request(required)
        if not approved<=requested: raise PermissionError('Scope escalation')
        return {'granted':tuple(sorted(approved)),'missing_required':tuple(sorted(required-approved)),'complete':required<=approved}

    def grant_matrix(self,granted,actions):
        from collections.abc import Mapping
        if not isinstance(actions,Mapping) or len(actions)>100 or any(not isinstance(k,str) or not k for k in actions): raise ValueError('Invalid actions')
        grant=self.request(granted)
        return {k:self.grant_report(grant,required) for k,required in actions.items()}

    def allowed_actions(self,granted,actions):
        return tuple(k for k,row in self.grant_matrix(granted,actions).items() if row['permitted'])

    def denied_actions(self,granted,actions):
        return tuple(k for k,row in self.grant_matrix(granted,actions).items() if not row['permitted'])

    def require_action(self,granted,actions,action):
        if action not in actions: raise PermissionError('Unknown action')
        return self.require_scopes(granted,actions[action])

    def minimum_grant(self,actions):
        from collections.abc import Mapping
        if not isinstance(actions,Mapping) or len(actions)>100: raise ValueError('Invalid actions')
        return tuple(sorted(set().union(*(self.request(v) for v in actions.values()))))

    def policy_difference(self,other):
        if not isinstance(other,ScopePolicy): raise TypeError('Expected policy')
        return {'added':tuple(sorted(other.allowed-self.allowed)),'removed':tuple(sorted(self.allowed-other.allowed)),'defaults_added':tuple(sorted(other.defaults-self.defaults)),'defaults_removed':tuple(sorted(self.defaults-other.defaults))}
