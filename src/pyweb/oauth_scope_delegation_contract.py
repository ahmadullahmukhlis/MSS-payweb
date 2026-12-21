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

from dataclasses import dataclass

@dataclass(frozen=True)
class DelegationGrant:
    subject: str
    audience: str
    scopes: str
    expires_at: int

def delegation_identity(value):
    if not isinstance(value,str) or not 1<=len(value)<=256 or not value.isprintable() or value.strip()!=value:
        raise ValueError("Invalid identity")
    return value

def delegation_time(value):
    if type(value) is not int or not 0<=value<2**63:
        raise ValueError("Invalid timestamp")
    return value

def delegation_grant(policy,subject,audience,scopes,expires_at):
    if not isinstance(policy,ScopePolicy) or scopes is None:
        raise ValueError("Explicit scopes required")
    granted=policy.scope_string(scopes)
    if not granted:raise ValueError("Empty grant")
    return DelegationGrant(delegation_identity(subject),delegation_identity(audience),granted,delegation_time(expires_at))

def delegation_document(grant):
    if not isinstance(grant,DelegationGrant):raise TypeError("Expected grant")
    return {"subject":grant.subject,"audience":grant.audience,"scopes":grant.scopes,"expires_at":grant.expires_at}

def delegation_load(policy,document):
    if not isinstance(document,dict) or set(document)!={"subject","audience","scopes","expires_at"}:
        raise ValueError("Invalid grant document")
    return delegation_grant(policy,**document)

def delegation_remaining(grant,now):
    return max(0,delegation_time(grant.expires_at)-delegation_time(now))

def delegation_require(policy,grant,*,subject,audience,required,now):
    grant=delegation_load(policy,delegation_document(grant))
    if grant.subject!=delegation_identity(subject) or grant.audience!=delegation_identity(audience) or delegation_remaining(grant,now)==0:
        raise PermissionError("Grant denied")
    policy.require_scopes(grant.scopes,required)
    return grant

def delegation_child(policy,parent,requested,*,audience,ceiling,expires_at,now,required=()):
    parent=delegation_load(policy,delegation_document(parent))
    if parent.audience!=delegation_identity(audience) or not delegation_time(now)<delegation_time(expires_at)<=parent.expires_at:
        raise PermissionError("Delegation lifetime or audience denied")
    scopes=delegate_scopes(policy,parent.scopes,requested,ceiling=ceiling,required=required)
    return delegation_grant(policy,parent.subject,audience,scopes,expires_at)

def delegation_dependency(policy,resolve,*,audience,required,clock):
    from fastapi import Request,HTTPException
    from .orm_tools import sync_call
    audience=delegation_identity(audience);required=policy.request(required)
    if not callable(resolve) or not callable(clock):raise TypeError("Expected callbacks")
    def dependency(request:Request):
        grant=sync_call(resolve,request)
        if grant is None:raise HTTPException(401,"Authentication required",headers={"WWW-Authenticate":"Bearer","Cache-Control":"no-store"})
        try:return delegation_require(policy,grant,subject=grant.subject,audience=audience,required=required,now=sync_call(clock))
        except (AttributeError,TypeError,ValueError,PermissionError):raise HTTPException(403,"Delegation denied",headers={"Cache-Control":"no-store"}) from None
    return dependency

def delegation_guard(policy,handler,*,audience,required,clock):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(clock):raise TypeError("Expected callbacks")
    audience=delegation_identity(audience);required=policy.request(required)
    def invoke(grant,*args,**kwargs):
        delegation_require(policy,grant,subject=grant.subject,audience=audience,required=required,now=sync_call(clock))
        return sync_call(handler,*args,**kwargs)
    return invoke
